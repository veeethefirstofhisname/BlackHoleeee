#include "GlSky.h"

#include "GlacierLine.h"
#include "GlPlay.h"
#include "Async/Async.h"
#include "Async/Future.h"
#include "Async/ParallelFor.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "RHI.h"
#if __has_include("RHITypes.h")
#include "RHITypes.h"
#endif
#include "UObject/ConstructorHelpers.h"
#include "UObject/UObjectGlobals.h"
#include "GlCore.h"

// behind GlCore.h, which has thrown the macros of Windows away that this one would meet
THIRD_PARTY_INCLUDES_START
#if defined(_MSC_VER)
#pragma warning(push)
#pragma warning(disable : 4018 4100 4127 4146 4189 4244 4245 4267 4305 4334 4389 4456 4457 4458 4459 4505 4701 4702 4703 4706 4800 4804 4805 4806 4996)
#endif
#include "gl_wake.h"
#if defined(_MSC_VER)
#pragma warning(pop)
#endif
THIRD_PARTY_INCLUDES_END

namespace
{
	/// how thick the air in front of things looks. The engine wrote the name of this function with one letter missing (5.3 to 5.6 for certain): this takes whichever is there. It has to stay a template
	template <class T> void Distance(T& Air, float Scale)
	{
		if constexpr (requires { Air.SetAerialPespectiveViewDistanceScale(Scale); }) Air.SetAerialPespectiveViewDistanceScale(Scale);
		else Air.SetAerialPerspectiveViewDistanceScale(Scale);
	}

	TAutoConsoleVariable<int32> WakeOn(TEXT("gl.Wake"), 1, TEXT("Waves and foam behind boats and swimmers: 1 yes, 0 no"));

	/// The rules reckon the wake (core/gl_wake.h) on other threads: a picture shows what was begun in the picture before, and the rules know that
	struct FWake
	{
		gl::Swells Movers;
		TUniquePtr<gl::Wake> Water;
		TFuture<void> Work;
		double Clock = -1, Waits = 0;
		bool bShown = false;
		FWake() = default;
		FWake(const FWake&) = delete;
		FWake& operator=(const FWake&) = delete;
		~FWake() { if (Work.IsValid()) Work.Wait(); }
	};

	// ------------------------------------------------------------------ sun and moon
	constexpr double Rad = 3.14159265358979323846 / 180, LakeAboveSea = .564;      // km
	// The story begins on 28 August 2026 (day 0), Lake Brienz, summer time. Then the sun stands so: 6:40 half a degree below the horizon (chapter 1, dawn, sunrise 6:42), 13:20 53 degrees,
	// 15:20 46, 17:30 27, 18:40 15, 19:50 3.6 degrees (chapter 7: the last red light, sunset 20:16 while the carriage comes out over the bridge). Late September would have dark night in both chapters.
	// In that night the moon is full. After 29 days the date starts again: the season stays, and the moon is where it was
	constexpr double FirstDay = 9735.5 - 2 / 24., Lat = 46.7 * Rad, East = 8.0;     // days since noon of 1 January 2000, Greenwich

	struct FStar { double High = 0, Way = 0; };       // degrees: above the horizon, from north to east
	struct FHeaven { FStar Sun, Moon; double Lit = 0, Turn = 0; };      // Lit: light of the moon, 1 = full; Turn: turn of the stars, radians

	/// what the air bends upwards near the horizon, degrees
	double Bent(double H) { return H < -2 ? 0 : 1.02 / FMath::Tan((H + 10.3 / (H + 5.11)) * Rad) / 60 * gl::soft(-2, -.9, H); }

	FStar Seen(double Long, double Wide, double Tilt, double Turn)
	{
		const double Right = FMath::Atan2(FMath::Sin(Long) * FMath::Cos(Tilt) - FMath::Tan(Wide) * FMath::Sin(Tilt), FMath::Cos(Long)), Up = FMath::Asin(FMath::Sin(Wide) * FMath::Cos(Tilt) + FMath::Cos(Wide) * FMath::Sin(Tilt) * FMath::Sin(Long)), H = Turn - Right;
		FStar S;
		S.High = FMath::Asin(FMath::Sin(Lat) * FMath::Sin(Up) + FMath::Cos(Lat) * FMath::Cos(Up) * FMath::Cos(H)) / Rad;
		S.Way = FMath::Atan2(-FMath::Sin(H) * FMath::Cos(Up), FMath::Sin(Up) * FMath::Cos(Lat) - FMath::Cos(Up) * FMath::Sin(Lat) * FMath::Cos(H)) / Rad;
		if (S.Way < 0) S.Way += 360;
		return S;
	}

	/// the short formulas of the Astronomical Almanac: sun to .01 degree, moon to .3 degree
	FHeaven Heaven(double Hour, int32 Day)
	{
		const double N = FirstDay + ((Day % 29) + 29) % 29 + Hour / 24, T = N / 36525, G = (357.528 + .9856003 * N) * Rad, Tilt = (23.439 - 4e-7 * N) * Rad;
		const auto S = [](double Degrees) { return FMath::Sin(FMath::Fmod(Degrees, 360.) * Rad); };
		const double Sun = FMath::Fmod(280.460 + .9856474 * N + 1.915 * FMath::Sin(G) + .020 * FMath::Sin(2 * G), 360.) * Rad;
		const double Moon = FMath::Fmod(218.32 + 481267.881 * T + 6.29 * S(135.0 + 477198.87 * T) - 1.27 * S(259.3 - 413335.36 * T) + .66 * S(235.7 + 890534.22 * T) + .21 * S(269.9 + 954397.74 * T) - .19 * S(357.5 + 35999.05 * T) - .11 * S(186.5 + 966404.03 * T), 360.) * Rad;
		const double Wide = (5.13 * S(93.3 + 483202.02 * T) + .28 * S(228.2 + 960400.89 * T) - .28 * S(318.3 + 6003.15 * T) - .17 * S(217.6 - 407332.21 * T)) * Rad;
		FHeaven O;
		O.Turn = FMath::Fmod((18.697374558 + 24.06570982441908 * N) * 15 + East, 360.) * Rad;
		O.Sun = Seen(Sun, 0, Tilt, O.Turn);
		O.Moon = Seen(Moon, Wide, Tilt, O.Turn);
		O.Moon.High -= .95 * FMath::Cos(O.Moon.High * Rad);                             // seen from the ground, not from the middle of the earth
		O.Sun.High += Bent(O.Sun.High);
		O.Moon.High += Bent(O.Moon.High);
		const double Away = 180 - FMath::Acos(FMath::Clamp(FMath::Cos(Wide) * FMath::Cos(Moon - Sun), -1., 1.)) / Rad;      // 0 full, 180 new
		O.Lit = FMath::Pow(10., -.4 * (.026 * Away + 4e-9 * Away * Away * Away * Away));
		return O;
	}

	/// from the eye to the star, axes of the rules
	gl::V3 Towards(const FStar& S) { return {FMath::Sin(S.Way * Rad) * FMath::Cos(S.High * Rad), FMath::Cos(S.Way * Rad) * FMath::Cos(S.High * Rad), FMath::Sin(S.High * Rad)}; }

	// ------------------------------------------------------------------ light
	constexpr double SunLux = 127500, MoonLux = .27, MoonHelp = 3;                    // above the air; the atmosphere of the engine takes away what the way through the air costs, and its colour. MoonHelp: a camera cannot see what an eye sees at night

	/// light of sun and clear sky on level ground, lux
	double ClearDay(double High)
	{
		static const double P[][2] = {{-18, .0006}, {-15, .0015}, {-12, .008}, {-9, .12}, {-6, 3.4}, {-4, 30}, {-2, 200}, {0, 700}, {2, 1900}, {5, 6000}, {10, 14500}, {15, 25000}, {20, 36500}, {30, 60000}, {40, 81000}, {50, 98000}, {60, 110000}, {70, 118000}};
		constexpr int32 N = UE_ARRAY_COUNT(P);
		if (High <= P[0][0]) return P[0][1];
		for (int32 I = 1; I < N; ++I) if (High <= P[I][0]) return FMath::Exp(gl::lerp(FMath::Loge(P[I - 1][1]), FMath::Loge(P[I][1]), (High - P[I - 1][0]) / (P[I][0] - P[I - 1][0])));
		return P[N - 1][1];
	}

	/// the weather as it is shown: it runs behind the rules a little, so nothing jumps
	struct FWeather { double Cloud = .22, Rain = 0, Fog = .12, Wind = .15, Way = .6, Wet = 0, Storm = 0; };

	/// everything that follows from hour and weather, before the engine hears of it
	struct FLight
	{
		FHeaven Heaven;
		double Lux = 0;                               // on open level ground, all together
		double SunLux = 0, MoonLux = 0;               // for the two lights
		double Dark = 0;                              // 0 day, 1 night
		double EV = 0, Low = 0, High = 0;             // EV100 for the ground outside, and what the camera may choose
		double See = 0, Mist = 0, MistTop = 0;        // how far one sees near the lake, metres; the same for the bank of mist in the valley (0 = none), and after how many metres of height that is half
		double Dust = 0;                              // small particles in the whole air, scattering per kilometre
		double Bottom = 0, Tall = 0;                  // clouds, kilometres above the sea
	};

	FLight Reckon(double Hour, int32 Day, const FWeather& W, bool bCloudsShade)
	{
		using gl::lerp; using gl::soft;
		FLight L;
		L.Heaven = Heaven(Hour, Day);
		const double Sun = L.Heaven.Sun.High, Moon = L.Heaven.Moon.High;
		const double Under = (1 - .75 * FMath::Pow(FMath::Clamp(W.Cloud, 0., 1.), 3.4)) * lerp(1, .6, W.Rain) * lerp(1, .7, W.Storm);      // Kasten and Czeplak: a closed sky leaves a quarter
		// the moon takes over when the sun is well below the horizon: two lights with shadows at once would cost twice
		L.MoonLux = MoonLux * MoonHelp * L.Heaven.Lit * soft(-3, -8, Sun) * soft(-1.5, 1, Moon);
		L.SunLux = SunLux * (bCloudsShade ? 1 : lerp(1, .03, soft(.45, .97, W.Cloud)));                    // if nobody can tell the clouds how thick they are, the sun itself gets weaker
		L.Lux = (ClearDay(Sun) + .8 * L.MoonLux * FMath::Max(0., FMath::Sin(Moon * Rad))) * Under + .003;
		L.Dark = soft(FMath::Loge(1500.), FMath::Loge(40.), FMath::Loge(L.Lux));
		// A grey card in the light of this ground is grey in the picture (light / pi, and 1 in the picture is 2 to the power of EV). In the dark the picture gets darker as well, otherwise night would look like day
		const double Card = FMath::Log2(L.Lux / 3.14159265), Want = Card + 1.7 * soft(8, -1, Card);
		L.EV = -.8 + FMath::Loge(1 + FMath::Exp((Want + .8) * 2)) / 2;
		// mountains hide a low sun, and nobody knows exactly how dark a cloud is: there the camera may open more
		L.Low = L.EV - .7 - 1.3 * soft(20, 5, Sun) * soft(-6, 0, Sun) - .7 * soft(.5, .9, W.Cloud);
		L.High = FMath::Max(L.EV + .4, 4.5);
		// how far one sees: 60 km in the clearest air, some kilometres in a storm, less than one in mist
		L.See = 60000 * FMath::Exp(-5.5 * FMath::Pow(W.Fog, 1.1)) / (1 + 2 * W.Rain * W.Rain);
		// cold air stands on the lake in the morning until the sun has warmed it
		const double Cold = soft(.13, .36, W.Fog) * soft(17, 6, Sun) * (1 - W.Storm) * (1 - .8 * W.Rain);
		L.Mist = lerp(1 / 90000., 1 / 1500., Cold);
		L.MistTop = 16 + 40 * soft(.4, .8, W.Fog);
		L.Dust = .010 + .055 * W.Fog + .012 * W.Rain;
		L.Bottom = lerp(2.55, 1.75, soft(.35, 1, W.Cloud)) - .35 * W.Rain;
		L.Tall = lerp(1.5, 2.4, soft(.4, .9, W.Cloud)) + 2.6 * W.Storm;
		return L;
	}

	/// distance at which something black is still seen (2 percent contrast) to the density of the height fog: that one counts 2 to the power of -(density / 1000 per centimetre)
	double Density(double PerMetre) { return 3.912 * PerMetre / (.1 * .69314718); }

	/// tells the engine a number only when it has changed enough: many of its parts are made again after every word
	struct FHeard
	{
		double Last = 1e300;
		template <typename F> void operator()(double Want, double Step, F&& Say) { if (FMath::Abs(Want - Last) > Step) { Last = Want; Say(static_cast<float>(Want)); } }
	};

	// ------------------------------------------------------------------ rain
	constexpr int32 MaxDrops = 1600;
	constexpr double BoxWide = 11, BoxUp = 7, BoxDown = 5, RoofFar = 60;                    // metres around the eye; how far above the eye a roof still keeps the rain off
	struct FDrop { gl::V3 At; double End = 0; float Size = 1; bool bAsk = true, bOut = false; };      // End: height where it lands; bAsk: nobody has looked yet whether there is a roof; bOut: it falls in the open

	/// a box in which it never rains: a closed vehicle
	struct FDry { gl::Pose At; gl::V3 Mid, Half; };
	bool Holds(const FDry& D, const gl::V3& P, double More = 0)
	{
		const gl::V3 Q = P - D.At.at, L(-gl::dot(Q, D.At.left) - D.Mid.x, gl::dot(Q, D.At.forward) - D.Mid.y, gl::dot(Q, D.At.up) - D.Mid.z);
		return FMath::Abs(L.x) < D.Half.x + More && FMath::Abs(L.y) < D.Half.y + More && FMath::Abs(L.z) < D.Half.z + More;
	}

	constexpr int32 Looks = 40;                       // directions in which the eye looks for the sky
	gl::V3 Direction(int32 K)
	{
		const double Z = -.1 + 1.1 * (K + .5) / Looks, R = FMath::Sqrt(FMath::Max(0., 1 - Z * Z)), A = K * 2.399963;
		return {R * FMath::Cos(A), R * FMath::Sin(A), Z};
	}

	const FName Scalar_Cover(TEXT("Cover")), Scalar_Flash(TEXT("Flash")), Scalar_Stars(TEXT("Stars")), Scalar_Moon(TEXT("Moon")), Scalar_Strength(TEXT("Strength"));
}

struct AGlSky::FState
{
	FWeather W;
	double Hour = 9.5, Flash = 0, FlashWas = 0, FlashWay = 1.1;
	int32 Day = 0;
	bool bFirst = true, bPrepared = false, bTold = false;
	FName Cover;                                      // the parameter of the cloud material that says how much of the sky is covered
	double CoverZero = 0;
	bool bOwnClouds = false;
	gl::V3 Drift;                                     // how far the wind has carried the clouds, metres
	FLight L;
	// around the eye
	std::array<bool, Looks> Free{};
	int32 Next = 0, Known = 0;
	gl::V3 EyeWas, EyeSpeed;
	double Open = 1, Vehicle = 0, Under = 0;          // Open: share of the sky that is seen from the eye through the solid world; Vehicle: 1 in a closed one; Under: 1 under water
	std::vector<FDry> Dry;
	std::unordered_map<std::uint64_t, int> Kind;      // thing: number of its sheet, -1 = no closed vehicle
	std::vector<FDrop> Drop;
	gl::V3 Corner;                                    // place of the rain part
	std::uint32_t Dice = 1;
	TArray<FTransform> Lines;
	FWake Wake;
	// what the engine has heard
	FHeard Dust, Air, Bottom, Tall, Haze, Mist, MistTop, Glow, CoverSaid, FlashSaid, Stars, MoonSaid, Strength;
	FVector SunAt = FVector::ZeroVector, MoonAt = FVector::ZeroVector;
	bool bSunShadow = true, bMoon = false, bBolt = false, bRain = false;

	double Random() { Dice = Dice * 1664525u + 1013904223u; return (Dice >> 8) / 16777216.; }
};

AGlSky::AGlSky()
{
	PrimaryActorTick.bCanEverTick = false;            // Show() is called by the one who knows the rules
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	const auto Add = [this](USceneComponent* Part) { Part->SetupAttachment(RootComponent); Part->SetMobility(EComponentMobility::Movable); };

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Moon = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Moon"));
	Bolt = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Bolt"));
	for (UDirectionalLightComponent* Light : {Sun.Get(), Moon.Get(), Bolt.Get()})
	{
		Add(Light);
		Light->bAllowMegaLights = false;              // shadows from the real triangles, not from the simple copies that the rays meet
		Light->LightColor = FColor::White;            // the atmosphere gives the colour
	}
	Sun->Intensity = static_cast<float>(SunLux);
	Sun->bAtmosphereSunLight = true;
	Sun->AtmosphereSunLightIndex = 0;
	Sun->LightSourceAngle = .53f;
	Sun->bCastCloudShadows = true;
	Sun->CloudShadowExtent = 25;                      // kilometres. The usual 150 would make the edges of the shadows as soft as fog
	Sun->CloudShadowMapResolutionScale = 2;
	Sun->bPerPixelAtmosphereTransmittance = true;     // in the evening the peaks are still red when the valley is already grey
	Sun->ForwardShadingPriority = 2;                  // water, glass and spray take the light of one of these only
	Moon->Intensity = 0;
	Moon->bAtmosphereSunLight = true;
	Moon->AtmosphereSunLightIndex = 1;
	Moon->LightSourceAngle = .52f;
	Moon->ForwardShadingPriority = 1;
	Moon->SetVisibility(false);
	Bolt->Intensity = 0;
	Bolt->LightColor = FColor(214, 226, 255);
	Bolt->LightSourceAngle = 2;
	Bolt->SetVisibility(false);

	Atmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Atmosphere"));
	Add(Atmosphere);
	// the height 0 of the rules is the lake. The place of this part is the level of the sea, so the air is as thin and the clouds stand as high as they should
	Atmosphere->TransformMode = ESkyAtmosphereTransformMode::PlanetTopAtComponentTransform;
	Atmosphere->SetRelativeLocation(FVector(0, 0, -LakeAboveSea * 1e5));
	Atmosphere->BottomRadius = 6371;
	Atmosphere->GroundAlbedo = FColor(92, 100, 82);   // woods and meadows, about .13

	Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"));       // brings the cloud material of the engine with it
	Add(Clouds);
	Clouds->bUsePerSampleAtmosphericLightTransmittance = true;
	Clouds->GroundAlbedo = FColor(92, 100, 82);

	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Add(Fog);
	// no colour of its own: it is lit by the atmosphere (r.SupportSkyAtmosphereAffectsHeightFog)
	Fog->FogInscatteringLuminance = FLinearColor::Black;
	Fog->DirectionalInscatteringLuminance = FLinearColor::Black;
	Fog->FogHeightFalloff = 10 / 600.f;               // haze: half as thick every 600 m
	Fog->bEnableVolumetricFog = true;
	Fog->VolumetricFogDistance = 20000;
	Fog->VolumetricFogScatteringDistribution = .55f;  // drops of water throw the light mostly forwards
	Fog->VolumetricFogAlbedo = FColor(247, 247, 247);

	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	Add(SkyLight);
	SkyLight->bRealTimeCapture = true;
	SkyLight->Intensity = 1;
	SkyLight->bLowerHemisphereIsBlack = false;        // below the horizon the picture has the ground of the atmosphere, lit by the same sun
	SkyLight->bCloudAmbientOcclusion = true;

	Dome = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Dome"));
	Rain = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Rain"));
	NearLake = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("NearLake"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Ball(TEXT("/Engine/BasicShapes/Sphere.Sphere")), Stick(TEXT("/Engine/BasicShapes/Cube.Cube"));
	for (UStaticMeshComponent* Part : {Dome.Get(), static_cast<UStaticMeshComponent*>(Rain.Get()), NearLake.Get()})
	{
		Add(Part);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCastShadow(false);
		Part->SetReceivesDecals(false);
		Part->bAffectDynamicIndirectLighting = false;
		Part->bAffectDistanceFieldLighting = false;
		Part->bVisibleInRayTracing = false;
		Part->SetVisibility(false);
	}
	if (Ball.Succeeded()) Dome->SetStaticMesh(Ball.Object);
	if (Stick.Succeeded()) Rain->SetStaticMesh(Stick.Object);
	NearLake->BoundsScale = 40;                       // the mesh stays in the middle of the world and is shown up to 7 km away

	Picture = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Picture"));
	Picture->SetupAttachment(RootComponent);
	Picture->bUnbound = true;
	FPostProcessSettings& P = Picture->Settings;
#define GL_SET(Name, Value) P.bOverride_##Name = true; P.Name = Value
	// exposure: the camera measures the picture itself, but only between two values that Apply() moves with the light
	GL_SET(AutoExposureMethod, AEM_Histogram);
	GL_SET(AutoExposureBias, 0);
	GL_SET(AutoExposureLowPercent, 10);
	GL_SET(AutoExposureHighPercent, 90);
	GL_SET(AutoExposureMinBrightness, 13);
	GL_SET(AutoExposureMaxBrightness, 15);
	GL_SET(AutoExposureSpeedUp, 8);                   // stops per second: out of a tunnel quickly, into it a little slower
	GL_SET(AutoExposureSpeedDown, 4);
	GL_SET(LocalExposureHighlightContrastScale, .85f);
	GL_SET(LocalExposureShadowContrastScale, .85f);
	GL_SET(LocalExposureDetailStrength, 1);
	// curve of the film: a little softer in the dark than usual, colours are not pushed beyond what a screen can show
	GL_SET(FilmSlope, .86f);
	GL_SET(FilmToe, .50f);
	GL_SET(FilmShoulder, .27f);
	GL_SET(FilmBlackClip, 0);
	GL_SET(FilmWhiteClip, .04f);
	GL_SET(ExpandGamut, .25f);
	GL_SET(TemperatureType, TEMP_WhiteBalance);
	GL_SET(WhiteTemp, 6500);
	GL_SET(ColorSaturation, FVector4(1, 1, 1, 1));
	GL_SET(SceneColorTint, FLinearColor::White);
	// the glass: a good lens, clean
	GL_SET(BloomMethod, BM_SOG);
	GL_SET(BloomIntensity, .22f);
	GL_SET(BloomThreshold, -1);
	GL_SET(LensFlareIntensity, 0);
	GL_SET(BloomDirtMaskIntensity, 0);
	GL_SET(SceneFringeIntensity, 0);
	GL_SET(VignetteIntensity, .18f);
	GL_SET(FilmGrainIntensity, .06f);
	GL_SET(Sharpen, .35f);
	// a shutter of about 110 degrees at 60 pictures a second (.5 would be 180); the limit in percent of the width keeps the picture clear when the head turns quickly
	GL_SET(MotionBlurAmount, .3f);
	GL_SET(MotionBlurMax, 1.5f);
	GL_SET(MotionBlurTargetFPS, 60);
	GL_SET(DepthOfFieldSensorWidth, 36);
	GL_SET(DepthOfFieldFstop, 22);
	GL_SET(DepthOfFieldFocalDistance, 0);             // 0 = everything sharp
	// light that bounces, and mirrors
	GL_SET(DynamicGlobalIlluminationMethod, EDynamicGlobalIlluminationMethod::Lumen);
	GL_SET(ReflectionMethod, EReflectionMethod::Lumen);
	GL_SET(LumenRayLightingMode, ELumenRayLightingModeOverride::HitLightingForReflections);      // the lake and the windows show real materials; for the bounced light the simple way is enough
	GL_SET(LumenFinalGatherQuality, 1.5f);
	GL_SET(LumenReflectionQuality, 1.5f);
	GL_SET(LumenSceneLightingQuality, 1.5f);
	GL_SET(LumenSceneDetail, 1.5f);
	GL_SET(LumenSceneViewDistance, 40000);
	GL_SET(LumenMaxTraceDistance, 100000);            // with the usual 200 m daylight would leak into the long tunnel
	GL_SET(LumenSkylightLeaking, 0);
	GL_SET(LumenFrontLayerTranslucencyReflections, true);
#undef GL_SET
}

// ------------------------------------------------------------------ beginning and end
void AGlSky::Prepare()
{
	if (!State) State = MakeShared<FState>();
	FState& S = *State;
	if (S.bPrepared) return;
	S.bPrepared = true;
	const auto Find = [](const TCHAR* Name, const TCHAR* Without) -> UMaterialInterface*
	{
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/World/Looks/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!M) UE_LOG(LogGlacierLine, Warning, TEXT("sky: no material %s, %s"), Name, Without);
		return M;
	};
	// made while the program runs, so they must never be saved with the map
	const auto Own = [this](UMaterialInterface* M) { UMaterialInstanceDynamic* D = M ? UMaterialInstanceDynamic::Create(M, this) : nullptr; if (D) D->SetFlags(RF_Transient); return D; };

	Numbers = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/World/Looks/MPC_Valley.MPC_Valley"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Numbers) UE_LOG(LogGlacierLine, Warning, TEXT("sky: no MPC_Valley, so grass and water stand still"));

	UMaterialInterface* Cloud = Find(TEXT("M_sky_cloud"), TEXT("so the clouds of the engine take its place"));
	S.bOwnClouds = Cloud != nullptr;
	if (!Cloud) Cloud = Clouds->GetMaterial();
	if (const UMaterialInstanceDynamic* Old = Cast<UMaterialInstanceDynamic>(Cloud)) Cloud = Old->Parent;      // ours from an earlier start: such a one cannot be a parent
	if (!Cloud) Cloud = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst"));
	CloudLook = Own(Cloud);
	if (CloudLook)
	{
		float Zero = 0;
		for (const TCHAR* Name : {TEXT("Cover"), TEXT("Layout_GlobalCoverage"), TEXT("GlobalCoverage"), TEXT("CloudCoverage"), TEXT("Cloud Coverage")})
			if (CloudLook->GetScalarParameterValue(FName(Name), Zero)) { S.Cover = FName(Name); S.CoverZero = Zero; break; }
		if (S.Cover.IsNone()) UE_LOG(LogGlacierLine, Warning, TEXT("sky: %s has no number for how much of the sky is covered. The sun gets weaker instead when the sky closes"), *Cloud->GetPathName());
		Clouds->SetMaterial(CloudLook);
	}
	else UE_LOG(LogGlacierLine, Error, TEXT("sky: no material for the clouds at all"));

	DomeLook = Own(Find(TEXT("M_sky_dome"), TEXT("so there are no stars")));
	if (DomeLook && Dome->GetStaticMesh()) { Dome->SetMaterial(0, DomeLook); Dome->SetRelativeScale3D(FVector(3e5)); Dome->SetVisibility(true); }      // a ball of 1 m becomes one of 300 km

	UMaterialInterface* Water = Find(TEXT("M_sky_rain"), TEXT("so the drops are made of window glass"));
	if (!Water) Water = LoadObject<UMaterialInterface>(nullptr, *GlCore::Look("village", "window_glass"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	RainLook = Own(Water);
	if (RainLook) Rain->SetMaterial(0, RainLook);

	if (GetWorld() && GetWorld()->IsGameWorld())      // in the editor the coarse lake is enough, and nothing of this may be saved with the map
	{
		UStaticMesh* Fine = LoadObject<UStaticMesh>(nullptr, *GlCore::Model("lake/near"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (Fine)
		{
			NearLake->SetStaticMesh(Fine);
			LakeLook = Own(NearLake->GetMaterial(0));
			if (LakeLook) NearLake->SetMaterial(0, LakeLook);
		}
		else UE_LOG(LogGlacierLine, Warning, TEXT("sky: no fine water, so the lake is flat and shows inside the boats"));
	}
}

void AGlSky::Still()
{
	Prepare();
	State->W = FWeather();
	State->Hour = Hour;
	State->Day = 0;
	State->Flash = 0;
	State->Open = 1;
	State->Vehicle = State->Under = 0;
	Apply(true);
	Tell(nullptr);
}

void AGlSky::PostRegisterAllComponents()
{
	Super::PostRegisterAllComponents();
	// after loading, after placing, after every change by hand. In a running game Show() has the word
	if (!IsTemplate() && GetWorld() && !HasActorBegunPlay()) Still();
}

void AGlSky::BeginPlay()
{
	Super::BeginPlay();
	Still();
}

void AGlSky::EndPlay(const EEndPlayReason::Type Reason)
{
	State.Reset();
	Super::EndPlay(Reason);
}

#if WITH_EDITOR
void AGlSky::PostEditChangeProperty(FPropertyChangedEvent& Event)
{
	Super::PostEditChangeProperty(Event);
	if (!IsTemplate() && GetWorld() && !HasActorBegunPlay()) Still();
}
#endif

// ------------------------------------------------------------------ once per picture
void AGlSky::Show(const gl::Show& Now, float Seconds)
{
	Prepare();
	FState& S = *State;
	const double Dt = FMath::Clamp(static_cast<double>(Seconds), 0., .25);
	const gl::Air& A = Now.air;
	const bool bJump = S.bFirst || Now.words.black > .9;                               // behind the black picture everything may jump, and has to: when it opens again the new light must be there
	S.bFirst = false;

	const double Near = bJump ? 1 : 1 - FMath::Exp(-Dt / 1.2);
	const double Most = bJump ? 1e9 : .25 * Dt;                                      // even thrown weather needs some seconds: the sky never flips
	const auto Follow = [Near, Most](double& X, double Want) { if (FMath::IsFinite(Want)) X += FMath::Clamp((Want - X) * Near, -Most, Most); };
	Follow(S.W.Cloud, FMath::Clamp(A.cloud, 0., 1.));
	Follow(S.W.Rain, FMath::Clamp(A.rain, 0., 1.));
	Follow(S.W.Fog, FMath::Clamp(A.fog, 0., 1.));
	Follow(S.W.Wind, FMath::Clamp(A.wind, 0., 1.));
	Follow(S.W.Wet, FMath::Clamp(A.wet, 0., 1.));
	Follow(S.W.Storm, FMath::Clamp(A.storm, 0., 1.));
	Follow(S.W.Way, S.W.Way + FMath::UnwindRadians(A.wind_heading - S.W.Way));
	S.W.Way = FMath::UnwindRadians(S.W.Way);
	if (FMath::IsFinite(A.clock))
	{
		// the clock runs up to 60 times faster than time and is pushed a little on the computers of guests: small steps are taken over at once, a big one in the open picture becomes a quick run of the sun
		double Away = A.clock - S.Hour;
		Away -= 24 * FMath::RoundToDouble(Away / 24);
		S.Hour += bJump || FMath::Abs(Away) < .01 ? Away : FMath::Clamp(Away * (1 - FMath::Exp(-Dt * 3)), -Dt * .8, Dt * .8);
		if (S.Hour >= 24) S.Hour -= 24;
		if (S.Hour < 0) S.Hour += 24;
		S.Day = A.day;
	}
	S.Flash = FMath::IsFinite(A.flash) ? FMath::Clamp(A.flash, 0., 2.) : 0;
	if (S.Flash > S.FlashWas + .3 && S.FlashWas < .05) S.FlashWay = 2 * 3.14159265 * S.Random();
	S.FlashWas = S.Flash;
	S.Drift += gl::V3(FMath::Cos(S.W.Way), FMath::Sin(S.W.Way), 0) * ((3 + 22 * S.W.Wind) * Dt);

	Look(Now, Seconds);
	Apply(bJump);
	Drops(Now, Seconds);
	Tell(&Now);
	Trail(Now);
}

/// boats and swimmers leave waves and foam in the fine lake around the eye. Without any of them this costs nothing
void AGlSky::Trail(const gl::Show& Now)
{
	FWake& K = State->Wake;
	const double Went = K.Clock < 0 ? 0 : FMath::Clamp(Now.time - K.Clock, 0., .25);   // the clock of the game: in a pause the water stands still too
	K.Clock = Now.time;
	if (!LakeLook || Went <= 0) return;
	std::vector<gl::Swell> Who = K.Movers.look(Now, Went);
	if (WakeOn.GetValueOnGameThread() == 0) Who.clear();
	K.Waits += Went;
	static const FName WakeAt(TEXT("WakeAt")), WakeSide(TEXT("WakeSide")), Water(TEXT("T_wake"));
	if (K.Work.IsValid())
	{
		if (!K.Work.IsReady()) return;                // too slow for this picture: the next step gets the time of both
		K.Work.Reset();
		if (K.Water->still()) { if (K.bShown) LakeLook->SetVectorParameterValue(WakeAt, FLinearColor(0, 0, 0, 0)); K.bShown = false; }
		else
		{
			const int32 N = K.Water->cells();
			if (!WakePicture || WakePicture->GetSizeX() != N)
			{
				WakePicture = UTexture2D::CreateTransient(N, N, PF_FloatRGBA);
				if (!WakePicture) return;
				WakePicture->SRGB = false;
				WakePicture->NeverStream = true;
				WakePicture->Filter = TF_Bilinear;
				WakePicture->AddressX = WakePicture->AddressY = TA_Wrap;
				WakePicture->UpdateResource();
				LakeLook->SetTextureParameterValue(Water, WakePicture);
				LakeLook->SetScalarParameterValue(WakeSide, static_cast<float>(K.Water->side()));
			}
			// the graphics thread reads the copy later and throws it away
			const std::vector<std::uint16_t>& From = K.Water->halves();
			const uint32 Pitch = static_cast<uint32>(N) * 8;
			uint8* Copy = static_cast<uint8*>(FMemory::Malloc(From.size() * sizeof(std::uint16_t)));
			FMemory::Memcpy(Copy, From.data(), From.size() * sizeof(std::uint16_t));
			WakePicture->UpdateTextureRegions(0, 1, new FUpdateTextureRegion2D(0, 0, 0, 0, static_cast<uint32>(N), static_cast<uint32>(N)), Pitch, 8, Copy, [](auto* Bytes, const FUpdateTextureRegion2D* Regions) { FMemory::Free(const_cast<uint8*>(Bytes)); delete Regions; });
			LakeLook->SetVectorParameterValue(WakeAt, FLinearColor(static_cast<float>(K.Water->middle_x()), static_cast<float>(K.Water->middle_y()), static_cast<float>(1 / K.Water->half()), 0));
			K.bShown = true;
		}
	}
	if (Who.empty() && (!K.Water || K.Water->still())) { K.Waits = 0; return; }
	if (!K.Water)
	{
		K.Water = MakeUnique<gl::Wake>(FGlChoices::Get().Quality >= 2 ? 512 : 256);
		K.Water->spread = [](int Parts, const std::function<void(int)>& Part) { ParallelFor(Parts, [&Part](int32 I) { Part(I); }); };
	}
	K.Work = Async(EAsyncExecution::ThreadPool, [Lake = K.Water.Get(), Eye = Now.view.at, Who = MoveTemp(Who), Went = K.Waits] { Lake->step(Eye, Who, Went); });
	K.Waits = 0;
}

void AGlSky::Look(const gl::Show& Now, float Seconds)
{
	FState& S = *State;
	const gl::V3& Eye = Now.view.at;
	const double Dt = FMath::Max(0.f, Seconds);
	S.Under += ((Now.view.under_water ? 1 : 0) - S.Under) * (1 - FMath::Exp(-Dt / .08));

	// closed vehicles near the eye: it does not rain in them, and through their windows comes less light
	S.Dry.clear();
	bool bIn = false;
	if (Now.view.inside || S.W.Rain > .01)
	{
		if (S.Kind.size() > 4000) S.Kind.clear();
		const std::vector<gl::RideSheet>& Sheets = gl::ride_sheets();
		for (const gl::Drawn& D : Now.things)
		{
			if (D.on != 0) continue;
			const auto [It, bNew] = S.Kind.try_emplace(D.key, -1);
			if (bNew) for (std::size_t K = 0; K < Sheets.size(); ++K) if (Sheets[K].closed && Sheets[K].model == D.model) { It->second = static_cast<int>(K); break; }
			if (It->second < 0) continue;
			const gl::RideSheet& R = Sheets[static_cast<std::size_t>(It->second)];
			if (gl::length(D.at.at - Eye) > R.half.y + BoxWide * 1.5) continue;
			S.Dry.push_back({D.at, R.mid, R.half});
			bIn = bIn || Holds(S.Dry.back(), Eye);
		}
	}
	S.Vehicle += ((bIn ? 1 : 0) - S.Vehicle) * (1 - FMath::Exp(-Dt / .3));

	// how much of the sky the solid world leaves free: two looks in every picture, all of them after a jump
	const UGlPlay* Play = UGlPlay::Get(this);
	const std::shared_ptr<const gl::Valley> Valley = Play ? Play->Valley() : nullptr;
	if (!Valley) return;
	const bool bNew = S.Known < Looks || gl::length(Eye - S.EyeWas) > 15;
	if (!bNew && Dt > 0) S.EyeSpeed += ((Eye - S.EyeWas) / Dt - S.EyeSpeed) * (1 - FMath::Exp(-Dt / .1));
	else if (bNew) S.EyeSpeed = gl::V3();
	S.EyeWas = Eye;
	for (int32 I = 0; I < (bNew ? Looks : 2); ++I) { S.Next = (S.Next + 1) % Looks; S.Free[static_cast<std::size_t>(S.Next)] = !Valley->world.ray(Eye, Direction((S.Next * 7) % Looks), 90).ok; }
	S.Known = Looks;
	double Open = 0;
	for (const bool b : S.Free) Open += b;
	Open /= Looks;
	S.Open = bNew ? Open : S.Open + (Open - S.Open) * (1 - FMath::Exp(-Dt / .25));
}

void AGlSky::Apply(bool bJump)
{
	using gl::lerp; using gl::soft;
	FState& S = *State;
	const FWeather& W = S.W;
	const FLight& L = S.L = Reckon(S.Hour, S.Day, W, !S.Cover.IsNone());
	const double Rock = soft(.12, .02, S.Open);       // 1 deep in a tunnel or in a room without windows: there is no sky and no haze of the valley

	// --- sun, moon, lightning. Strength and colour of a light cost nothing, its direction costs all kept shadows, everything else makes it anew
	const auto Turn = [](UDirectionalLightComponent* Light, FVector& Was, const gl::V3& To, double Step)
	{
		const FVector Way = -GlCore::Way(To);
		if (FVector::DotProduct(Way, Was) > FMath::Cos(FMath::Max(Step, .0001) * Rad)) return;
		Was = Way;
		Light->SetWorldRotation(Way.Rotation());
	};
	Turn(Sun, S.SunAt, Towards(L.Heaven.Sun), SunStep);
	Sun->SetIntensity(static_cast<float>(L.SunLux));
	const double SunHigh = L.Heaven.Sun.High;
	if (S.bSunShadow ? SunHigh < -1.6 : SunHigh > -1.2) { S.bSunShadow = !S.bSunShadow; Sun->SetCastShadows(S.bSunShadow); }      // below the horizon it only lights the high air
	if (S.bMoon != (L.MoonLux > 1e-4)) { S.bMoon = !S.bMoon; Moon->SetVisibility(S.bMoon); }
	if (S.bMoon) { Turn(Moon, S.MoonAt, Towards(L.Heaven.Moon), SunStep); Moon->SetIntensity(static_cast<float>(L.MoonLux)); }
	if (S.bBolt != (S.Flash > .004)) { S.bBolt = !S.bBolt; Bolt->SetVisibility(S.bBolt); if (S.bBolt) Bolt->SetWorldRotation((-GlCore::Way(gl::V3(FMath::Cos(S.FlashWay), FMath::Sin(S.FlashWay), 1.1))).Rotation()); }
	const double Flash = S.Flash * (2.5 * L.Lux + 30);      // always clearly brighter than what is there, but never only white
	if (S.bBolt) Bolt->SetIntensity(static_cast<float>(Flash));

	// --- air
	S.Dust(L.Dust, .0006, [this](float X) { Atmosphere->SetMieScatteringScale(X); Atmosphere->SetMieAbsorptionScale(X * .1f); });
	S.Air(1 - Rock, .03, [this](float X) { Distance(*Atmosphere, FMath::Max(X, .001f)); });
	S.Bottom(L.Bottom, .008, [this](float X) { Clouds->SetLayerBottomAltitude(X); });
	S.Tall(L.Tall, .02, [this](float X) { Clouds->SetLayerHeight(X); });
	const double Water = S.Under / 9, Thin = 1 - .98 * Rock;      // under water one sees 9 metres
	const double Haze = Density(FMath::Max(Thin / L.See, Water)), Mist = Density(Thin * L.Mist);
	S.Haze(FMath::Loge(Haze), .01, [this, Haze](float) { Fog->SetFogDensity(static_cast<float>(Haze)); });
	S.Mist(FMath::Loge(Mist), .01, [this, Mist](float) { Fog->SetSecondFogDensity(static_cast<float>(Mist)); });
	S.MistTop(L.MistTop, .3, [this](float X) { Fog->SetSecondFogHeightFalloff(10 / X); });      // 2 to the power of -(number / 1000 per centimetre)
	S.Glow(1 + 2.5 * S.Flash, .02, [this](float X) { SkyLight->SetIntensity(X); });

	// --- clouds and stars
	if (CloudLook)
	{
		if (!S.Cover.IsNone())
		{
			// the clouds of the engine: their number adds to a sky that is already half covered
			const double Cover = S.bOwnClouds ? W.Cloud : S.CoverZero + 1.4 * (W.Cloud - .35);
			S.CoverSaid(Cover, .001, [this, &S](float X) { CloudLook->SetScalarParameterValue(S.Cover, X); });
		}
		if (S.bOwnClouds)
		{
			static const FName Drift(TEXT("Drift")), Layer(TEXT("Layer"));
			CloudLook->SetVectorParameterValue(Layer, FLinearColor(static_cast<float>(L.Bottom - LakeAboveSea), static_cast<float>(L.Tall), 0));      // km above the lake, which is the zero of the world
			CloudLook->SetVectorParameterValue(Drift, FLinearColor(static_cast<float>(FMath::Fmod(S.Drift.x, 48000.) * 100), static_cast<float>(-FMath::Fmod(S.Drift.y, 48000.) * 100), static_cast<float>(W.Storm), static_cast<float>(W.Rain)));
			S.FlashSaid(Flash, L.Lux * .002, [this](float X) { CloudLook->SetScalarParameterValue(Scalar_Flash, X); });
		}
	}
	if (DomeLook)
	{
		S.Stars(soft(-5, -13, SunHigh), .004, [this](float X) { DomeLook->SetScalarParameterValue(Scalar_Stars, X); });
		// its face really shines with 4200 cd/m2 when it is full. No screen can show that beside the night, so there it is about one and a half stops brighter than white, and its dark seas stay visible
		S.MoonSaid(FMath::Min(4200., 3.5 * FMath::Exp2(L.EV)), .005, [this](float X) { DomeLook->SetScalarParameterValue(Scalar_Moon, X); });
		static const FName SunWay(TEXT("SunWay")), MoonWay(TEXT("MoonWay"));
		DomeLook->SetVectorParameterValue(SunWay, FLinearColor(GlCore::Way(Towards(L.Heaven.Sun))));
		DomeLook->SetVectorParameterValue(MoonWay, FLinearColor(GlCore::Way(Towards(L.Heaven.Moon))));
		if (SunHigh < -4)
		{
			// the sky of the stars seen from here: rows of the turn from the world of Unreal to an axis x at the point of spring, z at the pole
			static const FName Names[] = {FName(TEXT("StarX")), FName(TEXT("StarY")), FName(TEXT("StarZ"))};
			const double C = FMath::Cos(L.Heaven.Turn), D = FMath::Sin(L.Heaven.Turn), P = FMath::Sin(Lat), Q = FMath::Cos(Lat);
			const gl::V3 Row[3] = {{-D, -P * C, Q * C}, {C, -P * D, Q * D}, {0, Q, P}};
			for (int32 I = 0; I < 3; ++I) DomeLook->SetVectorParameterValue(Names[I], FLinearColor(GlCore::Way(Row[I])));
		}
	}

	// --- the camera
	FPostProcessSettings& P = Picture->Settings;
	const double Shut = FMath::Max(soft(.35, .04, S.Open), .75 * S.Vehicle);              // how much the eye is in a room
	const double Inside = lerp(FMath::Min(L.Low, 8.), 2.5, Rock), Low = lerp(L.Low, Inside, Shut);      // deep in the rock it is as dark by day as by night
	P.AutoExposureMinBrightness = static_cast<float>(Low - Brighter - 1.5 * S.Under);
	P.AutoExposureMaxBrightness = static_cast<float>(FMath::Max(L.High, Low + .1) - Brighter);
	P.AutoExposureSpeedUp = bJump ? 40.f : 8.f;
	P.AutoExposureSpeedDown = bJump ? 40.f : 4.f;
	// from a room the bright valley has to stay visible behind the window: the camera holds back the bright parts there more than outside
	P.LocalExposureHighlightContrastScale = static_cast<float>(lerp(.85, .55, Shut));
	P.LocalExposureShadowContrastScale = static_cast<float>(lerp(.85, .70, Shut));
	// lamps are orange beside daylight. A camera goes half way towards them at night
	const double Lamps = FMath::Max(L.Dark, .8 * Rock);
	P.WhiteTemp = static_cast<float>(lerp(6500, 5300, Lamps));
	P.ColorSaturation = FVector4(1, 1, 1, lerp(1, .88, L.Dark));
	const FLinearColor Green(.30f, .78f, .70f);
	P.SceneColorTint = FLinearColor::White + (Green - FLinearColor::White) * static_cast<float>(S.Under);
	// only among near things (dashboard, window frame) a trace of blur: at 3 m everything from half a metre to the mountains is sharp
	P.DepthOfFieldFocalDistance = S.Vehicle > .5 ? 300.f : 0.f;
}

// ------------------------------------------------------------------ rain
void AGlSky::Drops(const gl::Show& Now, float Seconds)
{
	FState& S = *State;
	const UGlPlay* Play = UGlPlay::Get(this);
	const std::shared_ptr<const gl::Valley> Valley = Play ? Play->Valley() : nullptr;
	const double Dt = FMath::Clamp(static_cast<double>(Seconds), 0., .1), Strong = S.W.Rain;
	const bool bRain = Strong > .02 && RainLook && Rain->GetStaticMesh() && S.Open > .01 && S.Under < .5;
	if (bRain != S.bRain) { S.bRain = bRain; Rain->SetVisibility(bRain); }
	if (!bRain) return;
	const gl::V3 Eye = Now.view.at, Air = gl::V3(FMath::Cos(S.W.Way), FMath::Sin(S.W.Way), 0) * (11 * S.W.Wind);
	if (S.Drop.empty())
	{
		S.Drop.resize(MaxDrops);
		for (FDrop& D : S.Drop) { D.Size = static_cast<float>(S.Random()); D.At = Eye + gl::V3((2 * S.Random() - 1) * BoxWide, (2 * S.Random() - 1) * BoxWide, gl::lerp(-BoxDown, BoxUp, S.Random())); }
		S.Lines.SetNum(MaxDrops);
	}
	if (Rain->GetInstanceCount() != MaxDrops)
	{
		TArray<FTransform> Empty;
		Empty.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), MaxDrops);
		Rain->ClearInstances();
		Rain->AddInstances(Empty, false);
	}
	// the part itself moves only now and then: places far from its own would lose their millimetres
	if (gl::length(Eye - S.Corner) > 60 || S.Corner.z == 0) { S.Corner = {FMath::RoundToDouble(Eye.x), FMath::RoundToDouble(Eye.y), FMath::RoundToDouble(Eye.z) + .5}; Rain->SetWorldLocation(GlCore::Place(S.Corner)); }
	S.Strength(gl::lerp(.6, 1, Strong), .01, [this](float X) { RainLook->SetScalarParameterValue(Scalar_Strength, X); });

	const int32 Count = FMath::Min(MaxDrops, static_cast<int32>(MaxDrops * FMath::Pow(Strong, .8)));
	// a streak is the way of a drop while the shutter is open, seen from the eye: beside a running train it lies nearly flat
	const gl::V3 Fall = Air + gl::V3(0, 0, -7.5), Rel = Fall - S.EyeSpeed;
	const FQuat Turn = FQuat::FindBetweenNormals(FVector::UpVector, GlCore::Way(gl::unit(Rel)));
	const double Long = FMath::Min(gl::length(Rel) / 70, .6);                                        // metres; the cube of the engine is 1 m
	int32 Asks = 20;                                                                 // looks for a roof in one picture; a drop that nobody has looked at yet stays invisible
	for (int32 I = 0; I < MaxDrops; ++I)
	{
		FTransform& Line = S.Lines[I];
		if (I >= Count) { Line.SetScale3D(FVector::ZeroVector); continue; }
		FDrop& D = S.Drop[static_cast<std::size_t>(I)];
		D.At += Fall * (Dt * (.8 + .4 * D.Size));
		const double Low = Eye.z - BoxDown;
		if (D.At.z < Low || (!D.bAsk && D.bOut && D.At.z < D.End)) { D.At = {Eye.x + (2 * S.Random() - 1) * BoxWide, Eye.y + (2 * S.Random() - 1) * BoxWide, Eye.z + BoxUp * (1 - .15 * S.Random())}; D.bAsk = true; }
		else if (D.At.z > Eye.z + BoxUp + 1) { D.At.z = gl::lerp(Low, Eye.z + BoxUp, S.Random()); D.bAsk = true; }
		// who is left behind by a moving eye comes in again on the other side
		for (double gl::V3::* Axis : {&gl::V3::x, &gl::V3::y}) { const double Off = D.At.*Axis - Eye.*Axis; if (FMath::Abs(Off) > BoxWide) { D.At.*Axis -= 2 * BoxWide * FMath::RoundToDouble(Off / (2 * BoxWide)); D.bAsk = true; } }
		if (D.bAsk && Valley && Asks > 0)
		{
			--Asks;
			// backwards along its way: is there a roof above? Then forwards: where does it land?
			const gl::V3 Up = -Fall;
			D.bOut = !Valley->world.ray(D.At, Up, RoofFar).ok;
			if (D.bOut) { const gl::Touch Ground = Valley->world.ray(D.At, Fall, 2 * (BoxUp + BoxDown)); D.End = Ground.ok ? Ground.at.z : -1e9; }
			D.bAsk = false;
		}
		bool bSeen = !D.bAsk && D.bOut;
		for (const FDry& Box : S.Dry) bSeen = bSeen && !Holds(Box, D.At, .06);
		const double Far = gl::length(D.At - Eye);
		bSeen = bSeen && Far > .35;
		const double Thick = FMath::Max(.0011 + .0009 * D.Size, Far * .00035);              // never much thinner than a point of the screen
		Line = FTransform(Turn, GlCore::Place(D.At - S.Corner), bSeen ? FVector(Thick, Thick, Long * (.7 + .5 * D.Size)) : FVector::ZeroVector);
	}
	Rain->BatchUpdateInstancesTransforms(0, S.Lines, false, true, true);
}

// ------------------------------------------------------------------ numbers for all materials
namespace
{
	/// Name0, Name1, ...
	TArray<FName> Row(const TCHAR* Name, int32 Count) { TArray<FName> A; for (int32 I = 0; I < Count; ++I) A.Add(FName(*FString::Printf(TEXT("%s%d"), Name, I))); return A; }
}

void AGlSky::Tell(const gl::Show* Now)
{
	UWorld* World = GetWorld();
	UMaterialParameterCollectionInstance* To = World && Numbers ? World->GetParameterCollectionInstance(Numbers) : nullptr;
	if (!To) return;
	static const FName Time(TEXT("Time")), Wet(TEXT("Wet")), Wind(TEXT("Wind")), WindHeading(TEXT("WindHeading")), Snow(TEXT("Snow")), Dark(TEXT("Dark"));
	static const FName Wave[8] = {FName(TEXT("Wave0")), FName(TEXT("Wave1")), FName(TEXT("Wave2")), FName(TEXT("Wave3")), FName(TEXT("Wave4")), FName(TEXT("Wave5")), FName(TEXT("Wave6")), FName(TEXT("Wave7"))};
	const FState& S = *State;
	bool bAll = To->SetScalarParameterValue(Time, Now ? static_cast<float>(FMath::Fmod(Now->time, 4096.)) : 0.f);
	bAll &= To->SetScalarParameterValue(Wet, static_cast<float>(S.W.Wet));
	bAll &= To->SetScalarParameterValue(Wind, static_cast<float>(S.W.Wind));
	bAll &= To->SetScalarParameterValue(WindHeading, static_cast<float>(S.W.Way));
	bAll &= To->SetScalarParameterValue(Snow, 0.f);
	bAll &= To->SetScalarParameterValue(Dark, static_cast<float>(S.L.Dark));
	// The text of the lake turns places back into metres of the rules itself, so the numbers go through as they are and never softened: the boats swim on exactly these waves
	const gl::Lake Calm;
	for (int32 I = 0; I < 8; ++I)
	{
		const auto K = static_cast<std::size_t>(I);
		const FLinearColor V = Now ? FLinearColor(static_cast<float>(Now->lake.height[K]), static_cast<float>(Now->lake.phase[K]), static_cast<float>(Now->lake.number[K]), static_cast<float>(Now->lake.heading[K]))
			: FLinearColor(static_cast<float>(Calm.size(I)), static_cast<float>(Calm.phase(I, 0)), static_cast<float>(gl::Lake::number(Calm.waves[K])), static_cast<float>(Calm.waves[K].heading));
		bAll &= To->SetVectorParameterValue(Wave[I], V);
	}
	// The fine water lies in a square around the eye. It moves in steps of 8 m, so its points always come back to the same places of the lake and the waves do not shiver. The coarse lake leaves this square out
	static const FName LakeEye(TEXT("LakeEye"));
	constexpr double Step = 8;
	const bool bFine = Now && NearLake->GetStaticMesh() && Now->view.at.z < 300;      // higher up nobody sees waves
	const gl::V3 Eye = bFine ? Now->view.at : gl::V3();
	if (NearLake->IsVisible() != bFine) NearLake->SetVisibility(bFine);
	FVector Middle = GlCore::Place(gl::V3(Step * FMath::RoundToDouble(Eye.x / Step), Step * FMath::RoundToDouble(Eye.y / Step), 0));
	bAll &= To->SetVectorParameterValue(LakeEye, FLinearColor(static_cast<float>(Middle.X), static_cast<float>(Middle.Y), 0, bFine ? 51200.f : 0.f));
	// and no water inside the ten nearest boats: A = place of the model and its number in the table of the material (-1: no boat), B = where its bow or stern (+y) looks, and how much it leans along and across
	struct FHull { double Far; const gl::Pose* At; int32 Kind; };
	TArray<FHull, TInlineAllocator<32>> Hulls;
	if (bFine) for (const gl::Drawn& Thing : Now->things)
	{
		static const char* const Kinds[] = {"boat_a", "boat_b", "sail_0", "sail_1"};
		if (Thing.on || Thing.at.at.z > 1) continue;      // lies on land
		for (int32 K = 0; K < 4; ++K) if (Thing.model == Kinds[K]) { Hulls.Add({gl::length(Thing.at.at - Eye), &Thing.at, K}); break; }
	}
	Hulls.Sort([](const FHull& A, const FHull& B) { return A.Far < B.Far; });
	static const TArray<FName> HullA = Row(TEXT("HullA"), 10), HullB = Row(TEXT("HullB"), 10);
	for (int32 I = 0; I < 10; ++I)
	{
		FLinearColor A(0, 0, 0, -1), B(0, 1, 0, 0);
		if (Hulls.IsValidIndex(I))
		{
			const gl::Pose& P = *Hulls[I].At;
			const FVector At = GlCore::Place(P.at), Along = GlCore::Way(P.forward);
			const double Flat = FMath::Max(FMath::Sqrt(P.forward.x * P.forward.x + P.forward.y * P.forward.y), .01), Side = FMath::Max(FMath::Sqrt(P.left.x * P.left.x + P.left.y * P.left.y), .01);
			A = FLinearColor(static_cast<float>(At.X), static_cast<float>(At.Y), static_cast<float>(At.Z), static_cast<float>(Hulls[I].Kind));
			B = FLinearColor(static_cast<float>(Along.X / Flat), static_cast<float>(Along.Y / Flat), static_cast<float>(P.forward.z / Flat), static_cast<float>(-P.left.z / Side));
		}
		bAll &= To->SetVectorParameterValue(HullA[I], A);
		bAll &= To->SetVectorParameterValue(HullB[I], B);
	}
	if (!bAll && !State->bTold) { State->bTold = true; UE_LOG(LogGlacierLine, Warning, TEXT("sky: MPC_Valley lacks some of its numbers, make the looks again (gl_setup.py)")); }
}
