// Words, instruments, loading picture and menu in plain Slate. Two widgets lie on top of each other: SGlWords only paints, SGlMenu is there while a menu is open and takes keys and mouse.
// Both count in units of 1/1080 of the height of the window, so one layout fits every size. Texts are cut into lines once and kept, not in every picture.
#include "GlHud.h"

#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/GameInstance.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/ICursor.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformApplicationMisc.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "IPAddress.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Layout/Geometry.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "SocketSubsystem.h"
#include "Styling/CoreStyle.h"
#include "UObject/WeakObjectPtr.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SViewport.h"
// what the other headers most probably bring along. Asked for by name, and only if it is there: so neither a missing nor a moved header can stop the build
#if __has_include("Fonts/SlateFontInfo.h")
#include "Fonts/SlateFontInfo.h"
#endif
#if __has_include("Input/CursorReply.h")
#include "Input/CursorReply.h"
#endif
#if __has_include("Input/Events.h")
#include "Input/Events.h"
#endif
#if __has_include("Input/Reply.h")
#include "Input/Reply.h"
#endif
#if __has_include("Layout/Visibility.h")
#include "Layout/Visibility.h"
#endif
#if __has_include("Rendering/SlateLayoutTransform.h")
#include "Rendering/SlateLayoutTransform.h"
#endif
#if __has_include("Styling/SlateBrush.h")
#include "Styling/SlateBrush.h"
#endif
#if __has_include("Types/PaintArgs.h")
#include "Types/PaintArgs.h"
#endif
#if __has_include("Types/SlateEnums.h")
#include "Types/SlateEnums.h"
#endif

#include "GlacierLine.h"
#include "GlPlay.h"
#include "GlSaves.h"
#include "GlCore.h"

namespace
{
	class SGlWords;
	class SGlMenu;

	/// the few things that the functions of GlHud and the two widgets share. There is one screen, except when the editor plays in several windows: then the newest one counts
	struct FGlShared
	{
		TWeakPtr<SGlWords> Words;
		TWeakPtr<SGlMenu> Menu;
		bool bGamepad = false;
		int32 Answer = 0;
		double AnswerUntil = 0;
	};
	FGlShared Shared;

	double Now() { return FPlatformTime::Seconds(); }
	double Toward(double A, double B, double Step) { return A < B ? FMath::Min(A + Step, B) : FMath::Max(A - Step, B); }
	double Smooth(double T) { T = FMath::Clamp(T, 0.0, 1.0); return T * T * (3 - 2 * T); }

	// ------------------------------------------------------------------ colours (linear)
	const FLinearColor White(1.f, 1.f, 1.f);
	const FLinearColor Quiet(.62f, .58f, .51f);          // warm grey: names of speakers, small headings
	const FLinearColor Red(.578f, .0319f, .0242f);       // #c8322b, the train
	const FLinearColor Bright(.80f, .085f, .062f);       // the same red for thin letters on a dark ground
	const FLinearColor Dark(.004f, .005f, .007f);
	const FLinearColor Paper(.863f, .791f, .645f);
	const FLinearColor Ink(.0232f, .0194f, .0160f);
	FLinearColor Fade(FLinearColor C, double A) { C.A *= static_cast<float>(FMath::Clamp(A, 0.0, 1.0)); return C; }

	// ------------------------------------------------------------------ letters
	enum class EFont : uint8 { Light, Regular, Serif };

	/// the engine has no serif font. Windows has a good one, it is only read from there and not part of the game
	FString SerifFile()
	{
#if PLATFORM_WINDOWS
		const FString File = FPlatformMisc::GetEnvironmentVariable(TEXT("WINDIR")) / TEXT("Fonts/georgia.ttf");
		if (IFileManager::Get().FileExists(*File)) return File;
#endif
		return FString();
	}
	/// Size in units of the picture. Slate counts letters in points, 72 on 96 units
	FSlateFontInfo Font(EFont Kind, double Size)
	{
		// they are never thrown away: at the end of the program that would happen after Slate has already gone
		static const FSlateFontInfo& Light = *new FSlateFontInfo(FCoreStyle::GetDefaultFontStyle("Light", 20));
		static const FSlateFontInfo& Regular = *new FSlateFontInfo(FCoreStyle::GetDefaultFontStyle("Regular", 20));
		static const FString File = SerifFile();
		static const FSlateFontInfo& Serif = *new FSlateFontInfo(File.IsEmpty() ? Regular : FSlateFontInfo(File, 20));
		FSlateFontInfo Made = Kind == EFont::Light ? Light : Kind == EFont::Regular ? Regular : Serif;
		Made.Size = static_cast<float>(Size * .75);
		return Made;
	}

	/// draws in units of the picture. In one group soft shapes lie below, then boxes, lines and letters; Up() begins a group above everything that was drawn before
	class FGlPen
	{
	public:
		FGlPen(const FGeometry& Area, FSlateWindowElementList& InOut, int32 InLayer) : Out(InOut), Layer(InLayer)
		{
			const FVector2D Size(Area.GetLocalSize());
			Unit = UnitOf(Size);
			W = Size.X / Unit;
			H = Size.Y / Unit;
			Picture = Area.MakeChild(FVector2f(static_cast<float>(W), static_cast<float>(H)), FSlateLayoutTransform(static_cast<float>(Unit)));
			Whole = FMath::Max(static_cast<double>(Area.GetAccumulatedLayoutTransform().GetScale()) * Unit, .01);
			// the edge that stays free. On very wide screens the words come nearer to the middle
			Edge = 64 + FMath::Max(W - 1920, 0.0) * .25;
			Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		}
		static double UnitOf(const FVector2D& Size) { return FMath::Max(FMath::Min(Size.Y / 1080, Size.X / 1440), .01); }

		double W = 0, H = 0, Edge = 0, Whole = 1, Alpha = 1;

		void Up() { Layer += 6; }
		int32 Top() const { return Layer + 6; }

		double Width(const FString& Text, EFont Kind, double Size) const
		{
			if (Text.IsEmpty()) return 0;
			const FVector2D Got(Measure->Measure(Text, Font(Kind, Size), static_cast<float>(Whole)));
			return Got.X / Whole;
		}
		/// a dark shape without edges, for words in front of snow: rounded boxes in each other, together they get darker like a soft step
		void Soft(double X, double Y, double Wide, double High, double Strength)
		{
			constexpr int32 Rings = 16;
			constexpr double Inside = 14, Reach = 62;
			static const TArray<FSlateRoundedBoxBrush> Brushes = [] { TArray<FSlateRoundedBoxBrush> B; for (int32 I = 0; I < Rings; ++I) B.Emplace(FLinearColor::White, static_cast<float>(8 + (Inside + Reach) * I / (Rings - 1))); return B; }();
			const double Most = FMath::Clamp(Strength * Alpha, 0.0, .95);
			if (Most < .01) return;
			double Before = 0;
			for (int32 I = Rings - 1; I >= 0; --I)
			{
				const double R = (Inside + Reach) * I / (Rings - 1) - Inside, Here = Most * Smooth(1 - static_cast<double>(I) / Rings);
				const FLinearColor Colour = Fade(Dark, (Here - Before) / (1 - Before));
				Before = Here;
				FSlateDrawElement::MakeBox(Out, Layer, Place(X - R, Y - R * .7, Wide + 2 * R, High + 1.4 * R), &Brushes[I], ESlateDrawEffect::None, Colour);
			}
		}
		/// darkness that ends softly towards the right
		void Side(double Wide, double Strength)
		{
			TArray<FSlateGradientStop> Stops;
			for (int32 I = 0; I <= 8; ++I) { const double T = I / 8.0; Stops.Emplace(FVector2f(static_cast<float>(Wide * T), static_cast<float>(H * T)), Fade(Dark, Strength * Alpha * (1 - Smooth((T - .35) / .65)))); }
			// "vertical" stands for the direction of the bars: the colour changes from left to right
			FSlateDrawElement::MakeGradient(Out, Layer, Place(0, 0, Wide, H), MoveTemp(Stops), Orient_Vertical);
		}
		void Box(double X, double Y, double Wide, double High, const FLinearColor& Colour)
		{
			const FLinearColor C = Fade(Colour, Alpha);
			if (C.A > .002f && Wide > 0 && High > 0) FSlateDrawElement::MakeBox(Out, Layer + 1, Place(X, Y, Wide, High), Plain(), ESlateDrawEffect::None, C);
		}
		void Line(std::initializer_list<FVector2f> Points, const FLinearColor& Colour, double Thick = 1.5)
		{
			const FLinearColor C = Fade(Colour, Alpha);
			if (C.A > .002f) FSlateDrawElement::MakeLines(Out, Layer + 2, Picture.ToPaintGeometry(), TArray<FVector2f>(Points), ESlateDrawEffect::None, C, true, static_cast<float>(FMath::Max(Thick * Whole, 1.0)));
		}
		void Frame(double X, double Y, double Wide, double High, const FLinearColor& Colour)
		{
			// four boxes and not one line with corners: Slate draws thorns at sharp corners
			const double T = FMath::Max(1.5, 1 / Whole);
			Box(X, Y, Wide, T, Colour); Box(X, Y + High - T, Wide, T, Colour); Box(X, Y + T, T, High - 2 * T, Colour); Box(X + Wide - T, Y + T, T, High - 2 * T, Colour);
		}
		/// Side: 0 the text begins at X, .5 X is its middle, 1 it ends there. Y is the top of the line
		void Text(double X, double Y, const FString& Words, EFont Kind, double Size, const FLinearColor& Colour, double Side = 0, bool bShadow = true)
		{
			const FLinearColor C = Fade(Colour, Alpha);
			if (Words.IsEmpty() || C.A < .004f) return;
			const double Wide = Width(Words, Kind, Size);
			const FSlateFontInfo Letters = Font(Kind, Size);
			X -= Wide * Side;
			if (bShadow) FSlateDrawElement::MakeText(Out, Layer + 3, Place(X, Y + 1.5, Wide + 2, Size * 1.25), Words, Letters, ESlateDrawEffect::None, Fade(Dark, .55 * C.A));
			FSlateDrawElement::MakeText(Out, Layer + 4, Place(X, Y, Wide + 2, Size * 1.25), Words, Letters, ESlateDrawEffect::None, C);
		}
		void Text(double X, double Y, const TArray<FString>& Lines, EFont Kind, double Size, double High, const FLinearColor& Colour, double Side = 0, bool bShadow = true)
		{
			for (int32 I = 0; I < Lines.Num(); ++I) Text(X, Y + I * High, Lines[I], Kind, Size, Colour, Side, bShadow);
		}
		double Widest(const TArray<FString>& Lines, EFont Kind, double Size) const { double Most = 0; for (const FString& Line : Lines) Most = FMath::Max(Most, Width(Line, Kind, Size)); return Most; }
		/// cuts a text into lines that are not wider than Wide. Costs time: keep the answer
		TArray<FString> Cut(const FString& Words, EFont Kind, double Size, double Wide) const
		{
			TArray<FString> Rows, Lines;
			Words.ParseIntoArray(Rows, TEXT("\n"), false);
			for (const FString& Row : Rows)
			{
				TArray<FString> Parts;
				Row.ParseIntoArray(Parts, TEXT(" "), true);
				FString Line;
				for (FString& Part : Parts)
				{
					const FString Longer = Line.IsEmpty() ? Part : Line + TEXT(" ") + Part;
					if (Width(Longer, Kind, Size) <= Wide) { Line = Longer; continue; }
					if (!Line.IsEmpty()) Lines.Add(Line);
					// one word that is wider than the whole line
					while (Part.Len() > 1 && Width(Part, Kind, Size) > Wide)
					{
						int32 N = Part.Len() - 1;
						while (N > 1 && Width(Part.Left(N), Kind, Size) > Wide) --N;
						Lines.Add(Part.Left(N));
						Part.RightChopInline(N);
					}
					Line = Part;
				}
				Lines.Add(Line);
			}
			return Lines;
		}

	private:
		static const FSlateBrush* Plain() { static const FSlateColorBrush B(FLinearColor::White); return &B; }
		FPaintGeometry Place(double X, double Y, double Wide, double High) const { return Picture.ToPaintGeometry(FVector2f(static_cast<float>(Wide), static_cast<float>(High)), FSlateLayoutTransform(FVector2f(static_cast<float>(X), static_cast<float>(Y)))); }

		FSlateWindowElementList& Out;
		FGeometry Picture;
		TSharedPtr<FSlateFontMeasure> Measure;
		double Unit = 1;
		int32 Layer = 0;
	};

	/// a text of the rules that is on the screen, already cut into lines
	struct FGlTold
	{
		std::string From;
		FString Text;
		TArray<FString> Lines;
		double Wide = 0, Size = 0, Whole = 0;
		bool bPad = false;

		/// true: it is a new text
		bool Set(const std::string& New)
		{
			// a text with a key in it, "{sand}", names another one as soon as the player takes the gamepad
			if (From == New && (bPad == Shared.bGamepad || New.find('{') == std::string::npos)) return false;
			From = New;
			bPad = Shared.bGamepad;
			Text = GlCore::Text(gl::teach::plain(From, bPad));
			Wide = 0;
			return true;
		}
		const TArray<FString>& Cut(const FGlPen& Pen, EFont Kind, double InSize, double InWide)
		{
			if (Wide != InWide || Size != InSize || Whole != Pen.Whole) { Wide = InWide; Size = InSize; Whole = Pen.Whole; Lines = Pen.Cut(Text, Kind, Size, Wide); }
			return Lines;
		}
	};
	/// one that comes and goes softly: the old words leave before the new ones appear
	struct FGlSoft : FGlTold
	{
		double Seen = 0, Age = 0;

		void Follow(const std::string& Want, double Seconds, double Come = .25, double Go = .2)
		{
			if (Want != From && Seen <= 0) { Set(Want); Age = 0; }
			else if (Want == From) Set(Want);
			const bool bStay = Want == From && !From.empty();
			Seen = Toward(Seen, bStay ? 1 : 0, Seconds / (bStay ? Come : Go));
			Age += Seconds;
		}
	};

	/// what is written on the loading picture, one after the other
	const TCHAR* const Sentences[] = {
		TEXT("The railway winds through the valley for six kilometres, over eleven bridges and through eleven tunnels."),
		TEXT("The great bridge has six arches and carries the track about sixty metres above the stream."),
		TEXT("The track bends all the way across the great bridge. From the coaches you can see your own engine."),
		TEXT("The mountains of this valley were measured with a laser. No ridge was drawn by hand."),
		TEXT("The valley is seven kilometres wide and eight kilometres long, and all of it is one place."),
		TEXT("Today is the last day of the old line. At sunset its tunnel is closed for ever."),
		TEXT("Wet rails are slippery. When the wheels of the engine slip, sand brings the grip back."),
		TEXT("The air brake answers late. Good drivers think of the platform long before they see it."),
		TEXT("The waves that you see on the big lake are the same ones that rock your boat."),
		TEXT("Take the waves with the bow. A boat that lies across them fills with water."),
		TEXT("The yellow post bus shares the narrow canyon road with everybody else. Its driver stops when you ask."),
		TEXT("The church bell strikes every full hour, and the light of the day moves on while you walk."),
	};

	// ------------------------------------------------------------------ the picture
	class SGlWords : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(SGlWords) {}
		SLATE_END_ARGS()

		void Construct(const FArguments&, UGlPlay* InPlay)
		{
			Play = InPlay;
			SetVisibility(EVisibility::HitTestInvisible);
			ForceVolatile(true);
			Begun = Now();
			First = FMath::RandRange(0, static_cast<int32>(UE_ARRAY_COUNT(Sentences)) - 1);
		}

		/// a conversation waits for an answer, or a page is being read: then arrows and mouse wheel belong to the screen
		int32 Answers() const { return IsPlaying() ? static_cast<int32>(Play->Now().words.answers.size()) : 0; }
		bool HasPage() const { return IsPlaying() && !Play->Now().words.page.empty(); }
		void Turn(int32 Step)
		{
			const int32 N = Answers();
			if (N > 0) Marked = FMath::Clamp(Marked + Step, 0, N - 1);
			else ScrollTo = FMath::Clamp(ScrollTo + Step * 114, 0.0, Longest);
		}
		int32 Chosen() const { const int32 N = Answers(); return N > 0 ? FMath::Clamp(Marked, 0, N - 1) + 1 : 0; }
		bool IsPlaying() const { return Play.IsValid() && Play->State() == EGlState::Playing && !Play->IsPaused(); }

		virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1, 1); }

		virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Area, const FSlateRect&, FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle&, bool) const override
		{
			const FVector2D Size(Area.GetLocalSize());
			if (Size.X < 8 || Size.Y < 8) return LayerId;
			const double Seconds = FMath::Clamp(static_cast<double>(Args.GetDeltaTime()), 0.0, .1);
			FGlPen Pen(Area, Out, LayerId);
			const UGlPlay* P = Play.Get();
			static const gl::Words Nothing;
			const EGlState State = P ? P->State() : EGlState::Reading;
			const gl::Words& W = P ? P->Now().words : Nothing;
			const bool bGame = State == EGlState::Playing;
			const FGlChoices& Choices = FGlChoices::Get();

			Shown = Toward(Shown, IsPlaying() ? 1 : 0, Seconds / .2);
			if (Shown > 0)
			{
				Pen.Alpha = Shown;
				Names(Pen, W);
				if (Choices.bInstruments) Instruments(Pen, W, Seconds);
				const bool bTalk = !W.said.empty() || !W.answers.empty() || !W.page.empty();
				Goal(Pen, W, Seconds);
				News(Pen, W, Seconds);
				Hint(Pen, W, bTalk, Seconds);
				Lessons(Pen, W, bTalk, Seconds);
				Pen.Up();
				Talk(Pen, W, Choices.bSubtitles, Seconds);
				Cast(Pen, W);
				Signs(Pen, W);
				Pen.Up();
				Page(Pen, W, Seconds);
			}
			Pen.Alpha = 1;
			Pen.Up();
			// the blackness belongs to the world, the title of a chapter may stand in front of it
			if ((bGame || State == EGlState::Menu) && W.black > 0) Pen.Box(-2, -2, Pen.W + 4, Pen.H + 4, FLinearColor(0, 0, 0, static_cast<float>(FMath::Min(W.black, 1.0))));
			Pen.Up();
			Pen.Alpha = Shown;
			Title(Pen, bGame ? W : Nothing, Seconds);
			const bool bLoads = State == EGlState::Reading || State == EGlState::Joining;
			if (bLoads && Loading <= 0) { Bar = 0; Begun = Now(); }
			Loading = Toward(Loading, bLoads ? 1 : 0, Seconds / (bLoads ? .2 : .8));
			if (Loading > 0) { Pen.Up(); Pen.Alpha = Smooth(Loading); Load(Pen, P, State, Seconds); }
			return Pen.Top();
		}

	private:
		TWeakObjectPtr<UGlPlay> Play;
		int32 First = 0;
		// OnPaint is const for Slate, but this is where the picture lives
		mutable double Begun = 0, Shown = 0, Loading = 1, Bar = 0, Dot = 0, Ride = 0, Kmh = 0, Lever = 0, Air = 0, Gas = 0, Rpm = 0, Slip = 0, Open = 0;
		mutable double SaidFor = 0, Speech = 0, Asked = 0, SaidWide = 0, SaidWhole = 0, Scroll = 0, ScrollTo = 0, Longest = 0;
		mutable int32 Marked = 0, Last = -1;
		mutable TArray<FGlTold> Seen;
		mutable FGlTold Together;
		mutable FGlSoft Aim, Tip, Head, Lesson;
		mutable FString Under;
		/// a line of keys, cut into rows that fit between the instruments
		struct FShort { TArray<FString> Keys; FString Words; double Wide = 0; };
		struct FShorts { TArray<TArray<FShort>> Rows; std::string From; bool bPad = false; double Room = 0, Whole = 0; };
		mutable FShorts TipRows, LessonRows;
		mutable TArray<FGlTold> Extras, Choice;
		mutable std::vector<std::string> ExtrasFrom;
		mutable double ExtrasSeen = 0;
		mutable std::string RideWas;
		mutable gl::Words Drive;
		mutable FGlTold Said, Who, Sheet, SheetHead;
		struct FPart { TArray<FString> Lines; double Until = 0; };
		mutable TArray<FPart> Parts;
		struct FNote { FGlTold Told; double In = 0, Y = -1; bool bStay = false; };
		mutable TArray<FNote> Notes;

		// ------------------------------------------------------------------ goal, hint, news, title
		void Goal(FGlPen& Pen, const gl::Words& W, double Seconds) const
		{
			if (!W.cast.empty()) return;      // the list of who one can be needs this place (Cast)
			Aim.Follow(W.goal, Seconds, .7, .3);
			if (W.extras != ExtrasFrom && ExtrasSeen <= 0) { ExtrasFrom = W.extras; Extras.SetNum(FMath::Min(static_cast<int32>(ExtrasFrom.size()), 5)); for (int32 I = 0; I < Extras.Num(); ++I) Extras[I].Set(ExtrasFrom[static_cast<std::size_t>(I)]); }
			for (FGlTold& E : Extras) { const std::string Same = E.From; E.Set(Same); }
			ExtrasSeen = Toward(ExtrasSeen, W.extras == ExtrasFrom && !ExtrasFrom.empty() ? 1 : 0, Seconds / .3);
			if (Aim.Seen <= 0 && ExtrasSeen <= 0) return;
			const double X = Pen.Edge, Wide = 430, All = Pen.Alpha;
			double Y = 60;
			// a new goal is bright for some seconds, then it only waits there
			const double Calm = 1 - .38 * Smooth((Aim.Age - 9) / 2);
			if (Aim.Seen > 0)
			{
				const TArray<FString>& Lines = Aim.Cut(Pen, EFont::Regular, 25, Wide);
				Pen.Alpha = All * Smooth(Aim.Seen) * Calm;
				const double Slide = 10 * (1 - Smooth(Aim.Seen));
				Pen.Soft(X, Y, Pen.Widest(Lines, EFont::Regular, 25), 30 + Lines.Num() * 33, .40);
				Pen.Box(X, Y + 11, 22, 2, Bright);
				Pen.Text(X + 32, Y, FString(TEXT("Goal")), EFont::Regular, 17, Quiet);
				Pen.Text(X - Slide, Y + 27, Lines, EFont::Regular, 25, 33, White);
				Y += 27 + Lines.Num() * 33 + 16;
			}
			if (ExtrasSeen > 0)
			{
				Pen.Alpha = All * Smooth(ExtrasSeen) * Calm * .82;
				for (FGlTold& Extra : Extras)
				{
					const TArray<FString>& Lines = Extra.Cut(Pen, EFont::Regular, 19, Wide - 32);
					if (Y + Lines.Num() * 25 > Pen.H * .62) break;
					Pen.Soft(X + 8, Y, 24 + Pen.Widest(Lines, EFont::Regular, 19), Lines.Num() * 25, .34);
					Pen.Frame(X + 7, Y + 8, 8, 8, Quiet);
					Pen.Text(X + 32, Y, Lines, EFont::Regular, 19, 25, White);
					Y += Lines.Num() * 25 + 10;
				}
			}
			Pen.Alpha = All;
		}

		/// name of a key of the rules on the device that the player holds
		static FString Key(const FString& Name)
		{
			if (!Shared.bGamepad) return Name;
			return Name == TEXT("E") ? FString(TEXT("A")) : Name == TEXT("Q") ? FString(TEXT("B")) : Name;
		}
		/// a key in its small frame; the answer is the width
		static double KeyWide(const FGlPen& Pen, const FString& Name) { return FMath::Max(Pen.Width(Name, EFont::Regular, 20) + 18, 34.0); }
		static void DrawKey(FGlPen& Pen, double X, double Y, const FString& Name, const FLinearColor& Colour, bool bShadow = true)
		{
			const double Wide = KeyWide(Pen, Name);
			Pen.Frame(X, Y, Wide, 34, Fade(Colour, .75));
			// a comma and a full stop would hardly be seen
			if (Name == TEXT(",") || Name == TEXT(".")) Pen.Text(X + Wide / 2, Y - 9, Name, EFont::Regular, 34, Colour, .5, bShadow);
			else Pen.Text(X + Wide / 2, Y + 5, Name, EFont::Regular, 20, Colour, .5, bShadow);
		}
		/// keys in their frames and what they do, in the middle of the picture. Y: top of the first row
		static void KeyLine(FGlPen& Pen, const gl::Words& W, const std::string& From, FShorts& Into, double Y, double Seen)
		{
			// beside the instruments there is less room
			const double Room = Pen.W - 2 * Pen.Edge - (W.ride.empty() ? 80 : 2 * 330), All = Pen.Alpha;
			if (Into.From != From || Into.bPad != Shared.bGamepad || Into.Room != Room || Into.Whole != Pen.Whole)
			{
				Into.From = From; Into.bPad = Shared.bGamepad; Into.Room = Room; Into.Whole = Pen.Whole;
				Into.Rows.Reset();
				double Full = 0;
				for (const gl::teach::Piece& P : gl::teach::pieces(From, Into.bPad))
				{
					FShort One;
					One.Words = GlCore::Text(P.words);
					One.Wide = Pen.Width(One.Words, EFont::Regular, 23);
					for (const std::string& K : P.keys) { One.Keys.Add(GlCore::Text(K)); One.Wide += KeyWide(Pen, One.Keys.Last()) + (One.Keys.Num() == 1 ? 14 : 6); }
					if (Into.Rows.Num() == 0 || Full + 46 + One.Wide > Room) { Into.Rows.AddDefaulted(); Full = -46; }
					Full += 46 + One.Wide;
					Into.Rows.Last().Add(MoveTemp(One));
				}
			}
			Pen.Alpha = All * Seen;
			for (const TArray<FShort>& Row : Into.Rows)
			{
				double Wide = -46;
				for (const FShort& One : Row) Wide += One.Wide + 46;
				double X = (Pen.W - Wide) / 2;
				Pen.Soft(X, Y, Wide, 34, .50);
				for (const FShort& One : Row)
				{
					for (int32 I = 0; I < One.Keys.Num(); ++I) { DrawKey(Pen, X, Y, One.Keys[I], White); X += KeyWide(Pen, One.Keys[I]) + (I + 1 < One.Keys.Num() ? 6 : 14); }
					Pen.Text(X, Y + 3, One.Words, EFont::Regular, 23, White);
					X += Pen.Width(One.Words, EFont::Regular, 23) + 46;
				}
				Y += 46;
			}
			Pen.Alpha = All;
		}
		/// keys that this player needs now for the first time (core/gl_teach.h), below the hint
		void Lessons(FGlPen& Pen, const gl::Words& W, bool bTalk, double Seconds) const
		{
			static const std::string None;
			Lesson.Follow(bTalk ? None : W.lesson, Seconds, .3, .2);
			if (Lesson.Seen > 0) KeyLine(Pen, W, Lesson.From, LessonRows, Pen.H - 122, Smooth(Lesson.Seen));
		}
		void Hint(FGlPen& Pen, const gl::Words& W, bool bTalk, double Seconds) const
		{
			static const std::string None;
			const std::string& Want = bTalk ? None : W.hint;
			Tip.Follow(Want, Seconds, .2, .12);
			const double All = Pen.Alpha;
			Dot = Toward(Dot, Want.compare(0, 3, "E  ") == 0 ? 1 : 0, Seconds / .15);
			if (Dot > 0) { Pen.Alpha = All * Dot; Pen.Box(Pen.W / 2 - 3, Pen.H / 2 - 3, 6, 6, FLinearColor(0, 0, 0, .35f)); Pen.Up(); Pen.Box(Pen.W / 2 - 2, Pen.H / 2 - 2, 4, 4, Fade(White, .85)); }
			Pen.Alpha = All;
			if (Tip.Seen > 0) KeyLine(Pen, W, Tip.From, TipRows, Pen.H - 172, Smooth(Tip.Seen));
			Pen.Alpha = All;
		}

		void News(FGlPen& Pen, const gl::Words& W, double Seconds) const
		{
			for (FNote& N : Notes) N.bStay = false;
			for (const std::string& Text : W.news)
			{
				FNote* Old = Notes.FindByPredicate([&](const FNote& N) { return !N.bStay && N.Told.From == Text; });
				if (!Old) { Old = &Notes.AddDefaulted_GetRef(); Old->Told.Set(Text); }
				Old->Told.Set(Text);
				Old->bStay = true;
			}
			const double All = Pen.Alpha, Wide = 400;
			double Y = 60;
			for (FNote& N : Notes)
			{
				N.In = Toward(N.In, N.bStay ? 1 : 0, Seconds / .35);
				const TArray<FString>& Lines = N.Told.Cut(Pen, EFont::Regular, 21, Wide);
				const double High = Lines.Num() * 28, In = Smooth(N.In);
				// the ones below move up slowly when one has gone
				N.Y = N.Y < 0 ? Y : N.Y + (Y - N.Y) * (1 - FMath::Exp(-Seconds * 9));
				if (N.Y + High < Pen.H * .62)
				{
					const double Right = Pen.W - Pen.Edge + (1 - In) * 70;
					const double Widest = Pen.Widest(Lines, EFont::Regular, 21);
					Pen.Alpha = All * In;
					Pen.Soft(Right - 16 - Widest, N.Y, Widest + 16, High, .48);
					Pen.Box(Right - 2, N.Y + 4, 2, High - 6, Bright);
					Pen.Text(Right - 16, N.Y, Lines, EFont::Regular, 21, 28, White, 1);
				}
				Y += (High + 18) * In;
			}
			Notes.RemoveAll([](const FNote& N) { return !N.bStay && N.In <= 0; });
			Pen.Alpha = All;
		}

		void Title(FGlPen& Pen, const gl::Words& W, double Seconds) const
		{
			// the words are taken away a little before their time is over, so that they have gone when it ends
			static const std::string None;
			Head.Follow(W.title_left > .8 ? W.title : None, Seconds, 1.0, .8);
			if (!W.title.empty() && W.title == Head.From) Under = GlCore::Text(W.under_title);
			if (Head.Seen <= 0) return;
			const double All = Pen.Alpha, X = Pen.W / 2, Y = Pen.H * .33;
			Pen.Alpha = All * Smooth(Head.Seen);
			const TArray<FString>& Lines = Head.Cut(Pen, EFont::Light, 92, Pen.W - 4 * Pen.Edge);
			const double Wide = Pen.Widest(Lines, EFont::Light, 92);
			Pen.Soft(X - Wide / 2, Y, Wide, 60 + Lines.Num() * 112, .38);
			if (!Under.IsEmpty()) Pen.Text(X, Y, Under, EFont::Regular, 24, Quiet, .5);
			const double Long = 90 * Smooth(Head.Age / 1.6);
			Pen.Box(X - Long / 2, Y + 44, Long, 2, Bright);
			Pen.Text(X, Y + 56, Lines, EFont::Light, 92, 112, White, .5);
			Pen.Alpha = All;
		}

		// ------------------------------------------------------------------ the conversation
		/// two lines at most stay on the screen. What is longer is shown in parts, each as long as its share of the letters
		void Share(const FGlPen& Pen, double Wide) const
		{
			Parts.Reset();
			TArray<FString> Whole;
			FString Rest = Said.Text, One;
			for (int32 I = 0; I < Rest.Len(); ++I)
			{
				One.AppendChar(Rest[I]);
				const TCHAR C = Rest[I];
				if ((C == TEXT('.') || C == TEXT('!') || C == TEXT('?')) && I + 1 < Rest.Len() && Rest[I + 1] == TEXT(' ')) { Whole.Add(One.TrimStartAndEnd()); One.Reset(); }
			}
			if (!One.TrimStartAndEnd().IsEmpty()) Whole.Add(One.TrimStartAndEnd());
			FString Piece;
			const auto Close = [&] { if (Piece.IsEmpty()) return; const TArray<FString> L = Pen.Cut(Piece, EFont::Regular, 29, Wide); for (int32 I = 0; I < L.Num(); I += 2) { FPart& P = Parts.AddDefaulted_GetRef(); P.Lines.Add(L[I]); if (I + 1 < L.Num()) P.Lines.Add(L[I + 1]); } Piece.Reset(); };
			for (const FString& S : Whole)
			{
				const FString Longer = Piece.IsEmpty() ? S : Piece + TEXT(" ") + S;
				// "You as well." alone would be gone before it is read: it stays with what follows
				if (Piece.Len() < 40 || Pen.Cut(Longer, EFont::Regular, 29, Wide).Num() <= 2) { Piece = Longer; continue; }
				Close();
				Piece = S;
			}
			Close();
			double All = 0, Sum = 0;
			constexpr double Eye = 20;             // letters that a new part costs before the first word is read
			for (const FPart& P : Parts) { All += Eye; for (const FString& L : P.Lines) All += L.Len(); }
			// how long the rules let a line stay (core/gl_plot.h: seconds)
			const double Time = 2 + .06 * static_cast<double>(Said.From.size());
			for (FPart& P : Parts) { Sum += Eye; for (const FString& L : P.Lines) Sum += L.Len(); P.Until = Time * Sum / FMath::Max(All, 1.0); }
		}
		void Talk(FGlPen& Pen, const gl::Words& W, bool bSubtitles, double Seconds) const
		{
			const double All = Pen.Alpha;
			const int32 N = FMath::Min(static_cast<int32>(W.answers.size()), 9);
			// answers
			bool bNew = Choice.Num() != N;
			for (int32 I = 0; I < N && !bNew; ++I) bNew = Choice[I].From != W.answers[static_cast<std::size_t>(I)];
			if (N > 0 && bNew) { Choice.SetNum(N); for (int32 I = 0; I < N; ++I) Choice[I].Set(W.answers[static_cast<std::size_t>(I)]); Marked = FMath::Clamp(W.chosen, 0, N - 1); Asked = 0; }
			Asked = Toward(Asked, N > 0 ? 1 : 0, Seconds / .2);
			if (N == 0 && Asked <= 0) Choice.Reset();
			// beside the instruments there is less room
			const double Wide = FMath::Min(1180.0, Pen.W - 2 * Pen.Edge - (W.ride.empty() ? 80 : 2 * 330));
			double Y = Pen.H - 92;
			if (Asked > 0 && Choice.Num() > 0)
			{
				double Widest = 0, High = 0;
				for (FGlTold& C : Choice) { const TArray<FString>& L = C.Cut(Pen, EFont::Regular, 25, Wide - 64); High += L.Num() * 32 + 12; Widest = FMath::Max(Widest, Pen.Widest(L, EFont::Regular, 25)); }
				const double X = (Pen.W - Widest - 58) / 2;
				Y -= High;
				Pen.Alpha = All * Smooth(Asked);
				Pen.Soft(X, Y, Widest + 58, High - 12, .56);
				double Row = Y;
				for (int32 I = 0; I < Choice.Num(); ++I)
				{
					const TArray<FString>& L = Choice[I].Lines;
					const bool bOn = I == FMath::Clamp(Marked, 0, Choice.Num() - 1);
					if (bOn) Pen.Box(X - 16, Row + 2, 3, L.Num() * 32 - 2, Bright);
					Pen.Frame(X, Row + 1, 30, 30, Fade(bOn ? White : Quiet, bOn ? .9 : .6));
					Pen.Text(X + 15, Row + 5, FString::FromInt(I + 1), EFont::Regular, 18, bOn ? White : Quiet, .5);
					Pen.Text(X + 48, Row, L, EFont::Regular, 25, 32, Fade(White, bOn ? 1 : .68));
					Row += L.Num() * 32 + 12;
				}
				Y -= 26;
			}
			// what somebody else chooses at the moment, and who has read the line already (core/gl_together.h)
			if (N == 0 && Asked <= 0 && !W.sees.empty())
			{
				Seen.SetNum(static_cast<int32>(W.sees.size()));
				double High = 0;
				for (int32 I = 0; I < Seen.Num(); ++I) { Seen[I].Set(W.sees[static_cast<std::size_t>(I)]); High += Seen[I].Cut(Pen, EFont::Regular, 21, Wide - 64).Num() * 28 + 6; }
				Y -= High;
				double Row = Y;
				for (FGlTold& C : Seen) { const TArray<FString>& L = C.Cut(Pen, EFont::Regular, 21, Wide - 64); Pen.Text(Pen.W / 2, Row, L, EFont::Regular, 21, 28, Fade(Quiet, .62), .5); Row += L.Num() * 28 + 6; }
				Y -= 14;
			}
			if (!W.together.empty()) { Together.Set(W.together); Y -= 24; Pen.Text(Pen.W / 2, Y, Together.Text, EFont::Regular, 17, Fade(Quiet, .85), .5); Y -= 8; }
			// the line that is spoken. Without subtitles it is written only when an answer depends on it
			const bool bSaid = !W.said.empty() && (bSubtitles || N > 0);
			if (bSaid && (W.said != Said.From || W.who != Who.From || Speech <= 0)) { if (W.said != Said.From) SaidFor = 0; Said.Set(W.said); Who.Set(W.who); SaidWide = 0; }
			Speech = Toward(Speech, bSaid ? 1 : 0, Seconds / .15);
			SaidFor += Seconds;
			if (Speech > 0 && !Said.Text.IsEmpty())
			{
				if (SaidWide != Wide || SaidWhole != Pen.Whole) { SaidWide = Wide; SaidWhole = Pen.Whole; Share(Pen, Wide); }
				if (Parts.Num() == 0) return;
				int32 K = 0;
				while (K + 1 < Parts.Num() && SaidFor > Parts[K].Until) ++K;
				const TArray<FString>& L = Parts[K].Lines;
				const double Widest = FMath::Max(Pen.Width(Who.Text, EFont::Regular, 20), Pen.Widest(L, EFont::Regular, 29));
				const double Name = Who.Text.IsEmpty() ? 0 : 30, High = L.Num() * 39 + Name, X = Pen.W / 2;
				Y -= High;
				Pen.Alpha = All * Smooth(Speech);
				Pen.Soft(X - Widest / 2, Y, Widest, High, .56);
				Pen.Text(X, Y, Who.Text, EFont::Regular, 20, Quiet, .5);
				Pen.Text(X, Y + Name, L, EFont::Regular, 29, 39, White, .5);
			}
			Pen.Alpha = All;
		}

		// ------------------------------------------------------------------ who one is, and signs to the others (core/gl_cast.h, core/gl_sign.h)
		void Cast(FGlPen& Pen, const gl::Words& W) const
		{
			if (W.cast.empty()) return;
			constexpr double Tall = 56;
			const double Wide = FMath::Min(640.0, Pen.W - 2 * Pen.Edge), X = Pen.Edge, High = Tall * static_cast<double>(W.cast.size()), Y = FMath::Max((Pen.H - High) / 2 - 20, 110.0);
			Pen.Soft(X - 6, Y - 46, Wide, High + 50, .56);
			Pen.Text(X + 10, Y - 40, W.cast_mark >= 0 ? TEXT("Who are you?   Up, Down") : TEXT("In the train"), EFont::Regular, 18, Quiet, 0);
			if (!W.code.empty()) Pen.Text(X + Wide - 22, Y - 42, FString::Printf(TEXT("Code for friends   %s"), *GlCore::Text(W.code)), EFont::Regular, 20, White, 1);
			for (std::size_t I = 0; I < W.cast.size(); ++I)
			{
				const gl::Words::Card& C = W.cast[I];
				const bool bOn = static_cast<int32>(I) == W.cast_mark, bGone = C.chosen && C.who != "You";
				const double Row = Y + Tall * static_cast<double>(I);
				if (bOn) Pen.Box(X - 8, Row + 3, 3, Tall - 12, Bright);
				Pen.Text(X + 10, Row, GlCore::Text(C.name), EFont::Regular, 23, Fade(White, bOn ? 1 : bGone ? .5 : .78), 0);
				Pen.Text(X + 10, Row + 28, GlCore::Text(C.line), EFont::Regular, 16, Fade(Quiet, bGone ? .5 : .85), 0);
				if (!C.who.empty()) Pen.Text(X + Wide - 22, Row + 3, GlCore::Text(C.who), EFont::Regular, 19, Fade(C.chosen ? Bright : Quiet, .9), 1);
			}
		}
		void Signs(FGlPen& Pen, const gl::Words& W) const
		{
			if (W.signs.empty()) return;
			double Wide = 0;
			for (const std::string& S : W.signs) Wide += Pen.Width(GlCore::Text(S), EFont::Regular, 21) + 74;
			double X = (Pen.W - Wide) / 2;
			const double Y = Pen.H - 240;
			Pen.Soft(X - 10, Y - 8, Wide, 46, .56);
			for (std::size_t I = 0; I < W.signs.size(); ++I)
			{
				const bool bOn = static_cast<int32>(I) == W.sign_mark;
				const FString Name = GlCore::Text(W.signs[I]);
				Pen.Frame(X, Y, 28, 28, Fade(bOn ? White : Quiet, bOn ? .9 : .6));
				Pen.Text(X + 14, Y + 4, FString::FromInt(static_cast<int32>(I) + 1), EFont::Regular, 17, bOn ? White : Quiet, .5);
				Pen.Text(X + 38, Y + 1, Name, EFont::Regular, 21, Fade(White, bOn ? 1 : .72), 0);
				if (bOn) Pen.Box(X, Y + 33, Pen.Width(Name, EFont::Regular, 21) + 38, 2, Bright);
				X += Pen.Width(Name, EFont::Regular, 21) + 74;
			}
		}

		// ------------------------------------------------------------------ a letter
		void Page(FGlPen& Pen, const gl::Words& W, double Seconds) const
		{
			const bool bOpen = !W.page.empty();
			if (bOpen) { if (Sheet.Set(W.page)) Scroll = ScrollTo = 0; SheetHead.Set(W.page_title); }
			Open = Toward(Open, bOpen ? 1 : 0, Seconds / .25);
			if (Open <= 0) return;
			const double All = Pen.Alpha, In = Smooth(Open), Wide = FMath::Min(840.0, Pen.W - 2 * Pen.Edge), Text = Wide - 150, X = (Pen.W - Wide) / 2;
			const TArray<FString>& Lines = Sheet.Cut(Pen, EFont::Serif, 25, Text);
			const TArray<FString>& Top = SheetHead.Cut(Pen, EFont::Serif, 22, Text);
			const double Head_ = 70 + Top.Num() * 31 + (Top.Num() > 0 ? 34 : 0), Foot = 84, Long = Lines.Num() * 38, Room = FMath::Min(Long, FMath::Max(Pen.H - 170 - Head_ - Foot, 76.0)), High = Head_ + Room + Foot;
			Longest = FMath::Max(Long - Room, 0.0);
			ScrollTo = FMath::Clamp(ScrollTo, 0.0, Longest);
			Scroll += (ScrollTo - Scroll) * (1 - FMath::Exp(-Seconds * 14));
			const double Y = (Pen.H - High) / 2 + 18 * (1 - In);
			Pen.Alpha = All * In;
			Pen.Box(-2, -2, Pen.W + 4, Pen.H + 4, FLinearColor(0, 0, 0, .38f));
			Pen.Up();
			Pen.Soft(X, Y + 8, Wide, High, .50);
			Pen.Box(X, Y, Wide, High, Paper);
			Pen.Up();
			Pen.Text(X + 75, Y + 62, Top, EFont::Serif, 22, 31, Fade(Ink, .72), 0, false);
			if (Top.Num() > 0) Pen.Line({FVector2f(static_cast<float>(X + 75), static_cast<float>(Y + Head_ - 16)), FVector2f(static_cast<float>(X + Wide - 75), static_cast<float>(Y + Head_ - 16))}, Fade(Ink, .35));
			for (int32 I = 0; I < Lines.Num(); ++I)
			{
				// a line goes away softly at both ends of the room for the text
				const double A = I * 38 - Scroll, Near = FMath::Min((A + 30) / 30, (Room - A - 8) / 30);
				if (Near > 0) Pen.Text(X + 75, Y + Head_ + A, Lines[I], EFont::Serif, 25, Fade(Ink, Longest > 0 ? Near : 1), 0, false);
			}
			if (Longest > 0) { const double Part = Room * Room / Long; Pen.Box(X + Wide - 38, Y + Head_, 1.5, Room, Fade(Ink, .18)); Pen.Box(X + Wide - 39, Y + Head_ + (Room - Part) * Scroll / Longest, 3.5, Part, Fade(Ink, .55)); }
			const FString K = Key(TEXT("E"));
			DrawKey(Pen, X + 75, Y + High - 58, K, Fade(Ink, .75), false);
			Pen.Text(X + 75 + KeyWide(Pen, K) + 14, Y + High - 54, FString(TEXT("Put it away")), EFont::Regular, 20, Fade(Ink, .75), 0, false);
			Pen.Alpha = All;
		}

		// ------------------------------------------------------------------ names over the other players
		void Names(FGlPen& Pen, const gl::Words& W) const
		{
			if (W.names.empty() || !Play.IsValid()) return;
			const gl::View& V = Play->Now().view;
			const double Sy = FMath::Sin(V.yaw), Cy = FMath::Cos(V.yaw), Sp = FMath::Sin(V.pitch), Cp = FMath::Cos(V.pitch), Sr = FMath::Sin(V.roll), Cr = FMath::Cos(V.roll);
			const gl::V3 Ahead(Sy * Cp, Cy * Cp, Sp), Flat(Cy, -Sy, 0), High(-Sy * Sp, -Cy * Sp, Cp), Right = Flat * Cr - High * Sr, Upward = High * Cr + Flat * Sr;
			// the player may have chosen another angle than the rules: what the camera really has counts
			double Angle = V.fov;
			if (const UGameInstance* Game = Play->GetGameInstance()) if (const APlayerController* C = Game->GetFirstLocalPlayerController()) if (C->PlayerCameraManager) Angle = C->PlayerCameraManager->GetFOVAngle();
			const double Lens = Pen.W / 2 / FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(Angle, 20.0, 160.0)) / 2), All = Pen.Alpha;
			for (const std::pair<std::string, gl::V3>& Name : W.names)
			{
				const gl::V3 D = Name.second - V.at;
				const double Deep = gl::dot(D, Ahead), Far = gl::length(D);
				if (Deep < .3) continue;
				const double X = Pen.W / 2 + Lens * gl::dot(D, Right) / Deep, Y = Pen.H / 2 - Lens * gl::dot(D, Upward) / Deep;
				if (X < 20 || X > Pen.W - 20 || Y < 30 || Y > Pen.H - 10) continue;
				Pen.Alpha = All * .92 * FMath::Clamp((90 - Far) / 40, 0.0, 1.0) * FMath::Clamp((Far - .5) / .7, 0.0, 1.0);
				Pen.Text(X, Y - 26, GlCore::Text(Name.first), EFont::Regular, 20, White, .5);
			}
			Pen.Alpha = All;
		}

		// ------------------------------------------------------------------ instruments
		static double Ease(double& Now_, double Want, double Seconds, double Speed = 14) { return Now_ += (Want - Now_) * (1 - FMath::Exp(-Seconds * Speed)); }
		/// a thin scale from -1 or 0 to 1 with what is set now
		static void Scale(FGlPen& Pen, double X, double Y, double Wide, const TCHAR* Name, double Value, bool bBoth, const FLinearColor& Colour)
		{
			Pen.Text(X, Y, FString(Name), EFont::Regular, 17, Quiet);
			const double Line = Y + 30, Zero = bBoth ? X + Wide / 2 : X, At = Zero + FMath::Clamp(Value, bBoth ? -1.0 : 0.0, 1.0) * (bBoth ? Wide / 2 : Wide);
			Pen.Box(X, Line, Wide, 1.5, Fade(White, .32));
			if (bBoth) Pen.Box(Zero - .75, Line - 5, 1.5, 11, Fade(White, .5));
			Pen.Box(FMath::Min(Zero, At), Line - .75, FMath::Abs(At - Zero), 3, Colour);
			Pen.Box(At - 1.25, Line - 6, 2.5, 13, White);
		}
		void Instruments(FGlPen& Pen, const gl::Words& W, double Seconds) const
		{
			if (!W.ride.empty()) { if (W.ride != RideWas) { RideWas = W.ride; Kmh = W.kmh; Lever = W.lever; Air = W.air; Gas = W.gas; Rpm = W.rpm; } Drive.kmh = W.kmh; Drive.limit = W.limit; Drive.lever = W.lever; Drive.air = W.air; Drive.gas = W.gas; Drive.rpm = W.rpm; Drive.gear = W.gear; Drive.hand_brake = W.hand_brake; Drive.slipping = W.slipping; }
			Ride = Toward(Ride, W.ride.empty() ? 0 : 1, Seconds / .3);
			if (Ride <= 0) return;
			Ease(Kmh, Drive.kmh, Seconds, 10); Ease(Lever, Drive.lever, Seconds); Ease(Air, Drive.air, Seconds); Ease(Gas, Drive.gas, Seconds); Ease(Rpm, Drive.rpm, Seconds, 10);
			Slip = Toward(Slip, Drive.slipping ? 1 : 0, Seconds / .15);
			const bool bTrain = RideWas == "train", bCar = RideWas == "car";
			const double All = Pen.Alpha, Wide = 270, High = bTrain ? 268 : bCar ? 196 : 176, X = Pen.W - Pen.Edge - Wide, Y = Pen.H - 58 - High;
			Pen.Alpha = All * Smooth(Ride);
			Pen.Soft(X, Y, Wide, High, .60);
			// the speed
			const int32 Speed = FMath::RoundToInt32(Kmh);
			const bool bFast = bTrain && Drive.limit > 0 && Drive.kmh > Drive.limit + 1;
			const FString Number = FString::FromInt(Speed);
			Pen.Text(X - 3, Y - 16, Number, EFont::Light, 84, bFast ? Bright : White);
			Pen.Text(X + 6 + Pen.Width(Number, EFont::Light, 84), Y + 48, FString(TEXT("km/h")), EFont::Regular, 18, Quiet);
			const double L = Y + 90;
			if (bTrain)
			{
				constexpr double Most = 100;
				Pen.Text(X + Wide, Y + 8, FString::Printf(TEXT("%d"), FMath::RoundToInt32(Drive.limit)), EFont::Light, 34, White, 1);
				Pen.Text(X + Wide, Y + 48, FString(TEXT("allowed")), EFont::Regular, 17, Quiet, 1);
				Pen.Box(X, L, Wide, 1.5, Fade(White, .32));
				Pen.Box(X, L - .75, Wide * FMath::Clamp(Kmh / Most, 0.0, 1.0), 3, bFast ? Red : White);
				const double Allowed = X + Wide * FMath::Clamp(Drive.limit / Most, 0.0, 1.0);
				Pen.Box(Allowed - 1.25, L - 8, 2.5, 17, Bright);
				Scale(Pen, X, L + 22, Wide, Lever > .02 ? TEXT("Power") : Lever < -.02 ? TEXT("Electric brake") : TEXT("Lever at zero"), Lever, true, Lever < 0 ? Quiet : White);
				Scale(Pen, X, L + 76, Wide, TEXT("Air brake"), Air, false, Quiet);
				Pen.Text(X, L + 130, FString(Drive.gear < 0 ? TEXT("Backward") : TEXT("Forward")), EFont::Regular, 17, Quiet);
			}
			else if (bCar)
			{
				Pen.Text(X + Wide, Y - 2, Drive.gear < 0 ? FString(TEXT("R")) : Drive.gear == 0 ? FString(TEXT("N")) : FString::FromInt(Drive.gear), EFont::Light, 50, White, 1);
				Pen.Text(X + Wide, Y + 56, FString(TEXT("gear")), EFont::Regular, 17, Quiet, 1);
				Scale(Pen, X, L + 8, Wide, TEXT("Turns"), Rpm / 7000, false, White);
				Pen.Text(X + Wide, L + 8, FString::Printf(TEXT("%d"), FMath::RoundToInt32(Rpm / 50) * 50), EFont::Regular, 17, White, 1);
				if (Drive.hand_brake) Pen.Text(X, L + 62, FString(TEXT("Hand brake")), EFont::Regular, 17, Bright);
			}
			else Scale(Pen, X, L + 8, Wide, Gas < -.02 ? TEXT("Gas, backward") : TEXT("Gas"), Gas, true, White);
			if (Slip > 0) { Pen.Alpha *= Slip; Pen.Text(X + Wide, bTrain ? L + 130 : bCar ? L + 62 : L + 54, bTrain ? GlCore::Text(gl::teach::plain("Wheels slip: {sand} for sand", Shared.bGamepad)) : FString(TEXT("Sliding")), EFont::Regular, 17, Bright, 1); }
			Pen.Alpha = All;
		}

		// ------------------------------------------------------------------ the loading picture
		mutable FString Fact;
		mutable TArray<FString> FactLines, TroubleLines;
		mutable FString TroubleWas;
		mutable double FactWide = 0;
		void Load(FGlPen& Pen, const UGlPlay* P, EGlState State, double Seconds) const
		{
			const double X = Pen.Edge + 86, Wide = FMath::Min(760.0, Pen.W - 2 * X), All = Pen.Alpha, Time = Now() - Begun;
			Pen.Box(-2, -2, Pen.W + 4, Pen.H + 4, FLinearColor(.0055f, .0068f, .0085f));
			Pen.Up();
			Pen.Text(X - 5, Pen.H * .40, FString(TEXT("Glacier Line")), EFont::Light, 96, White, 0, false);
			const double Y = Pen.H * .40 + 146;
			// the line never goes back, and it moves softly although the parts are ready in jumps
			if (State == EGlState::Reading && P) Bar = FMath::Max(Bar, Bar + (FMath::Clamp(P->Progress(), 0.0, 1.0) - Bar) * (1 - FMath::Exp(-Seconds * 5)));
			else if (State != EGlState::Joining) Bar = Toward(Bar, 1, Seconds);
			Pen.Box(X, Y, Wide, 1.5, Fade(White, .18));
			if (State == EGlState::Joining) { const double T = .5 - .5 * FMath::Cos(Time * 1.6); Pen.Box(X + T * (Wide - 90), Y - .5, 90, 2.5, Red); }
			else Pen.Box(X, Y - .5, Wide * Bar, 2.5, Red);
			FString Bad = P ? P->Trouble() : FString();
			// a host that says no answers with the title of an empty picture (core/gl_game.h: show)
			if (Bad.IsEmpty() && State == EGlState::Joining && P && !P->Now().words.title.empty() && P->Now().words.title != "Connecting") Bad = GlCore::Text(P->Now().words.title);
			if (!Bad.IsEmpty())
			{
				if (Bad != TroubleWas || FactWide != Wide) { TroubleWas = Bad; TroubleLines = Pen.Cut(Bad, EFont::Regular, 24, Wide); Last = -1; FactWide = Wide; }
				Pen.Text(X, Y + 30, TroubleLines, EFont::Regular, 24, 34, Bright, 0, false);
				return;
			}
			if (State == EGlState::Joining) { Pen.Text(X, Y + 30, FString(TEXT("Waiting for the valley of your friend.")), EFont::Regular, 24, Quiet, 0, false); return; }
			const double Turn = Time / 6, In = Turn - FMath::FloorToDouble(Turn);
			const int32 K = (static_cast<int32>(Turn) + First) % static_cast<int32>(UE_ARRAY_COUNT(Sentences));
			if (K != Last || FactWide != Wide) { Last = K; FactWide = Wide; FactLines = Pen.Cut(Sentences[K], EFont::Regular, 24, Wide); }
			Pen.Alpha = All * Smooth(FMath::Min(In, 1 - In) * 6 / .4);
			Pen.Text(X, Y + 30, FactLines, EFont::Regular, 24, 34, Quiet, 0, false);
			Pen.Alpha = All;
		}
	};

	// ------------------------------------------------------------------ the menu
	enum class EGlPage : uint8 { None, Main, Story, Valley, Chapters, Friends, Settings, Credits, Pause, Joining, Keys, Saves };
	enum class EGlRow : uint8 { Go, Pick, Slide, Write, Say, Keys };

	constexpr double LabelWide = 300, FieldWide = 300, RowHigh = 48;

	/// one line of the menu
	struct FGlRow
	{
		EGlRow Kind = EGlRow::Go;
		FString Label, Value, Help;
		bool bOn = true;                                   // false: grey, cannot be chosen
		double Gap = 0;                                    // free room above it
		TFunction<void()> Do;                              // Go
		TFunction<void(int32)> Turn;                       // Pick: one further (+1) or back
		TFunction<void(double)> Put;                       // Slide: 0 to 1
		double Part = 0, Step = .05;
		FString* Text = nullptr;                           // Write
		int32 Most = 16;
		FString Slot;                                      // a saved game
		double Wide = LabelWide;                           // room for the label
		bool bAddress = false;
		bool bLarge = false;                               // Say: one short word in large letters
		TArray<FString> Caps, Pad;                         // Keys: their names on the keyboard and on the gamepad
		// where the last picture has drawn it
		double Top = 0, High = 0;
		TArray<FString> Lines;
		bool Takes() const { return bOn && Kind != EGlRow::Say && Kind != EGlRow::Keys; }
	};

	class SGlMenu : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(SGlMenu) {}
		SLATE_END_ARGS()

		void Construct(const FArguments&, UGlPlay* InPlay)
		{
			Play = InPlay;
			SetVisibility(EVisibility::Collapsed);
			ForceVolatile(true);
			Address = Setting(TEXT("Address"));
		}

		/// once per picture, also while the menu is closed
		void Follow()
		{
			const EGlPage Want = Wanted();
			if (Want != Root)
			{
				const bool bWas = Root != EGlPage::None;
				Root = Want;
				Way.Reset();
				if (Want == EGlPage::None)
				{
					Leave();
					SetVisibility(EVisibility::Collapsed);
					if (bWas && bHeld) FSlateApplication::Get().SetAllUserFocusToGameViewport();
					bHeld = false;
				}
				else
				{
					Saves = Play->Saves();
					Seen = 0;
					SetVisibility(EVisibility::Visible);
					Enter(Want);
				}
			}
			if (Root == EGlPage::None) { NoteChapter(); return; }
			// the keys belong to the menu as long as it is open. Only from the game or from nobody, so that the editor beside it can still be used
			FSlateApplication& App = FSlateApplication::Get();
			if (App.IsActive() && !HasKeyboardFocus())
			{
				const TSharedPtr<SWidget> Holder = App.GetUserFocusedWidget(0);
				if (!bHeld || !Holder.IsValid() || Holder == App.GetGameViewport()) { App.SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly); }
			}
			bHeld = bHeld || HasKeyboardFocus();
			// the question whether to delete a game belongs to one line: whoever looks at another one has said no
			if (!Doomed.IsEmpty() && (!Rows.IsValidIndex(Focus) || Rows[Focus].Slot != Doomed)) { Doomed.Reset(); Fill(); }
			// friends come and go, a trouble appears: these lines are written again twice a second
			if (Now() - Filled > .5 && (Page() == EGlPage::Pause || Page() == EGlPage::Main)) Fill();
		}

		bool IsOpen() const { return Root != EGlPage::None; }

		bool Escape()
		{
			if (!Play.IsValid() || Play->State() == EGlState::Reading) return false;
			// one press can arrive twice, as a key of the menu and as a key of the game
			if (Now() - Escaped < .15) return true;
			Escaped = Now();
			if (Root == EGlPage::None) Play->Pause(true);
			else if (!Doomed.IsEmpty()) { Doomed.Reset(); Fill(); }
			else Back();
			return true;
		}

		virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1, 1); }
		virtual bool SupportsKeyboardFocus() const override { return true; }
		virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override { return FCursorReply::Cursor(EMouseCursor::Default); }

		// ------------------------------------------------------------------ keys
		virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent& Event) override
		{
			const FKey K = Event.GetKey();
			// full screen, console and the like stay with the engine
			if (Event.IsAltDown() || K.IsModifierKey() || K == EKeys::Tilde || (K.GetFName().ToString().StartsWith(TEXT("F")) && K.GetFName().ToString().Len() <= 3 && K != EKeys::F)) return FReply::Unhandled();
			FGlRow* Row = Rows.IsValidIndex(Focus) ? &Rows[Focus] : nullptr;
			const bool bWrite = Row && Row->Kind == EGlRow::Write;
			if (K == EKeys::Up || K == EKeys::Gamepad_DPad_Up || K == EKeys::Gamepad_LeftStick_Up || (K == EKeys::Tab && Event.IsShiftDown())) Move(-1);
			else if (K == EKeys::Down || K == EKeys::Gamepad_DPad_Down || K == EKeys::Gamepad_LeftStick_Down || K == EKeys::Tab) Move(1);
			else if (K == EKeys::Left || K == EKeys::Gamepad_DPad_Left || K == EKeys::Gamepad_LeftStick_Left) Change(-1);
			else if (K == EKeys::Right || K == EKeys::Gamepad_DPad_Right || K == EKeys::Gamepad_LeftStick_Right) Change(1);
			else if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || K == EKeys::Gamepad_Special_Right) { if (!Event.IsRepeat()) Escape(); }
			else if (K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom || (K == EKeys::SpaceBar && !bWrite)) { if (!Event.IsRepeat()) Take(); }
			else if (K == EKeys::Delete || K == EKeys::Gamepad_FaceButton_Left) Doom(Focus);
			else if (K == EKeys::BackSpace && bWrite) { Row->Text->LeftChopInline(1); Written(); }
			else if (K == EKeys::V && Event.IsControlDown() && bWrite) { FString Paste; FPlatformApplicationMisc::ClipboardPaste(Paste); Row->Text->Reset(); for (const TCHAR C : Paste) Type(Rows[Focus], C); }
			return FReply::Handled();
		}
		virtual FReply OnKeyChar(const FGeometry&, const FCharacterEvent& Event) override
		{
			if (Event.IsControlDown() || Event.IsAltDown()) return FReply::Handled();
			if (Rows.IsValidIndex(Focus) && Rows[Focus].Kind == EGlRow::Write) Type(Rows[Focus], Event.GetCharacter());
			return FReply::Handled();
		}
		// a stick that moves must not reach the game behind the menu
		virtual FReply OnAnalogValueChanged(const FGeometry&, const FAnalogInputEvent&) override { return FReply::Handled(); }

		// ------------------------------------------------------------------ mouse
		virtual FReply OnMouseMove(const FGeometry& Area, const FPointerEvent& Event) override
		{
			const FVector2D At = Point(Area, Event);
			if (bDrag && Rows.IsValidIndex(Focus)) Slide(At.X);
			else if (!Event.GetCursorDelta().IsNearlyZero()) { const int32 I = Under(At); if (I != INDEX_NONE) Focus = I; }
			return FReply::Handled();
		}
		virtual FReply OnMouseButtonDown(const FGeometry& Area, const FPointerEvent& Event) override
		{
			FReply Reply = FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
			const FVector2D At = Point(Area, Event);
			const int32 I = Under(At);
			if (Event.GetEffectingButton() == EKeys::RightMouseButton && I != INDEX_NONE) { Focus = I; Doom(I); }
			if (Event.GetEffectingButton() != EKeys::LeftMouseButton) return Reply;
			if (I == INDEX_NONE) return Reply;
			Focus = I;
			if (Rows[I].Kind == EGlRow::Slide) { bDrag = true; Slide(At.X); return Reply.CaptureMouse(SharedThis(this)); }
			if (Rows[I].Kind == EGlRow::Pick) Change(At.X < Left + LabelWide + 24 && At.X > Left + LabelWide - 12 ? -1 : 1);
			else if (Rows[I].Kind == EGlRow::Go) Take();
			return Reply;
		}
		virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override
		{
			if (!bDrag) return FReply::Handled();
			bDrag = false;
			return FReply::Handled().ReleaseMouseCapture();
		}
		virtual FReply OnMouseButtonDoubleClick(const FGeometry& Area, const FPointerEvent& Event) override { return OnMouseButtonDown(Area, Event); }
		virtual FReply OnMouseWheel(const FGeometry&, const FPointerEvent& Event) override { if (Page() == EGlPage::Saves && Event.GetWheelDelta() != 0) Move(Event.GetWheelDelta() > 0 ? -1 : 1); return FReply::Handled(); }
		virtual void OnMouseCaptureLost(const FCaptureLostEvent&) override { bDrag = false; }

		// ------------------------------------------------------------------ the picture
		virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Area, const FSlateRect&, FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle&, bool) const override
		{
			const FVector2D Size(Area.GetLocalSize());
			if (Size.X < 8 || Size.Y < 8 || Way.Num() == 0) return LayerId;
			const double Seconds = FMath::Clamp(static_cast<double>(Args.GetDeltaTime()), 0.0, .1);
			FGlPen Pen(Area, Out, LayerId);
			Left = Pen.Edge + 86;
			Seen = Toward(Seen, 1, Seconds / .25);
			Fresh = Toward(Fresh, 1, Seconds / .2);
			const EGlPage P = Page();
			if (P == EGlPage::Joining) { Pen.Alpha = Smooth(Seen); Draw(Pen, Pen.H - 150, Seconds); return Pen.Top(); }

			// the world stays visible at the right
			Dim += (((P == EGlPage::Credits || P == EGlPage::Friends || P == EGlPage::Keys || P == EGlPage::Saves) ? (P == EGlPage::Saves ? 1650 : 1500) : 1250) - Dim) * (1 - FMath::Exp(-Seconds * 10));
			Pen.Alpha = Smooth(Seen);
			if (Root == EGlPage::Pause) Pen.Box(-2, -2, Pen.W + 4, Pen.H + 4, FLinearColor(0, 0, 0, .30f));
			Pen.Side(FMath::Min(Dim, Pen.W), .86);
			Pen.Up();
			double Y = 118;
			if (P == EGlPage::Main)
			{
				Pen.Text(Left - 5, Y, FString(TEXT("Glacier Line")), EFont::Light, 84, White);
				Pen.Box(Left, Y + 118, 54, 2.5, Red);
				Pen.Text(Left + 70, Y + 104, FString(TEXT("The Lost Carriage")), EFont::Regular, 22, Quiet);
				Y = 318;
			}
			else
			{
				Pen.Box(Left, Y - 6, 54, 2.5, Red);
				Pen.Text(Left - 3, Y + 10, FString(Name(P)), EFont::Light, 56, White);
				Y = 224;
			}
			Pen.Alpha = Smooth(Seen) * Smooth(Fresh);
			Draw(Pen, Y, Seconds);

			// one sentence about the marked line, always in the same place
			const FString Help = Rows.IsValidIndex(Focus) ? Rows[Focus].Help : FString();
			if (Help != HelpWas || HelpWhole != Pen.Whole) { HelpWas = Help; HelpWhole = Pen.Whole; HelpLines = Pen.Cut(Help, EFont::Regular, 20, 640); }
			Pen.Text(Left, Pen.H - 176, HelpLines, EFont::Regular, 20, 28, Quiet);
			const FString Bad = Play.IsValid() ? Play->Trouble() : FString();
			if (!Bad.IsEmpty() && P == EGlPage::Main)
			{
				if (Bad != BadWas || BadWhole != Pen.Whole) { BadWas = Bad; BadWhole = Pen.Whole; BadLines = Pen.Cut(Bad, EFont::Regular, 21, 640); }
				const double High = BadLines.Num() * 29, At = Pen.H - 200 - High;
				Pen.Box(Left - 18, At + 3, 3, High - 4, Red);
				Pen.Text(Left, At, BadLines, EFont::Regular, 21, 29, White);
			}
			const bool bGame = Rows.IsValidIndex(Focus) && !Rows[Focus].Slot.IsEmpty();
			const FString Foot = !Doomed.IsEmpty() ? (Shared.bGamepad ? TEXT("A  Delete        B  Keep") : TEXT("Enter  Delete        Esc  Keep")) : bGame ? (Shared.bGamepad ? TEXT("A  Go on        X  Delete        B  Back") : TEXT("Enter  Go on        Del  Delete        Esc  Back")) : Shared.bGamepad ? TEXT("A  Choose        B  Back") : TEXT("Enter  Choose        Esc  Back");
			// friends can only meet with the same game: what theirs has to say as well
			if (P == EGlPage::Main && Play.IsValid()) Pen.Text(Pen.W - Pen.Edge - 24, Pen.H - 52, Play->Edition(), EFont::Regular, 15, Fade(Quiet, .55), 1);
			Pen.Text(Left, Pen.H - 74, Foot, EFont::Regular, 17, Fade(Quiet, .8));
			return Pen.Top();
		}

		// for the pages
		EGlPage Page() const { return Way.Num() > 0 ? Way.Last().Key : EGlPage::None; }

	private:
		TWeakObjectPtr<UGlPlay> Play;
		EGlPage Root = EGlPage::None;
		TArray<TPair<EGlPage, int32>> Way;                 // the pages one has gone through, with the line that was marked there
		TArray<FGlSaved> Saves;
		TArray<FGlRow> Rows;
		FString Address, HostAddress;
		FString Doomed;                                    // the saved game that waits for a second press before it is deleted
		mutable int32 First = 0;                           // the page of the saved games can be longer than the window: the first line that is seen
		bool bFriends = false, bHeld = false, bDrag = false, bChanged = false;
		int32 Focus = 0, Noted = 0, KeysOf = 0;
		double Filled = 0, Escaped = -1, SavedAt = -10, CopiedAt = -10;
		// OnPaint is const for Slate, but this is where the picture lives
		mutable double Left = 150, Seen = 0, Fresh = 1, Dim = 1250, Mark = 0, HelpWhole = 0, BadWhole = 0;
		mutable FString HelpWas, BadWas;
		mutable TArray<FString> HelpLines, BadLines;

		EGlPage Wanted() const
		{
			if (!Play.IsValid()) return EGlPage::None;
			switch (Play->State())
			{
			case EGlState::Menu: return EGlPage::Main;
			case EGlState::Joining: return EGlPage::Joining;
			case EGlState::Playing: return Play->IsPaused() ? EGlPage::Pause : EGlPage::None;
			default: return EGlPage::None;
			}
		}

		// ------------------------------------------------------------------ what is remembered between two games
		static FString Setting(const TCHAR* Key) { FString V; GlSaves::Get(TEXT("GlacierLine.Menu"), Key, V); return V; }
		static void Remember(const TCHAR* Key, const FString& V) { GlSaves::Set(TEXT("GlacierLine.Menu"), Key, V); GlSaves::Flush(); }
		/// the farthest chapter that somebody at this computer has seen begin
		void NoteChapter()
		{
			if (!Play.IsValid() || Play->State() != EGlState::Playing) return;
			const std::string& U = Play->Now().words.under_title;
			if (U.compare(0, 8, "Chapter ") != 0) return;
			const int32 N = std::atoi(U.c_str() + 8);
			if (N <= Noted) return;
			Noted = N;
			if (N > FCString::Atoi(*Setting(TEXT("Chapter")))) Remember(TEXT("Chapter"), FString::FromInt(N));
		}
		int32 Reached(int32 All) const
		{
			if (Setting(TEXT("AllChapters")) == TEXT("1")) return All;
			int32 Most = FMath::Max(FCString::Atoi(*Setting(TEXT("Chapter"))), 1);
			for (const FGlSaved& S : Saves) Most = FMath::Max(Most, S.Chapter);          // also in the copy of a friend's game
			return FMath::Min(Most, All);
		}
		static FString OwnAddress()
		{
			if (ISocketSubsystem* Net = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM))
			{
				bool bAll = false;
				const TSharedRef<FInternetAddr> At = Net->GetLocalHostAddr(*GLog, bAll);
				if (At->IsValid()) return At->ToString(false);
			}
			return FString();
		}

		// ------------------------------------------------------------------ going through the pages
		void Enter(EGlPage P)
		{
			if (P == EGlPage::Saves && Play.IsValid()) Saves = Play->Saves();
			if (Way.Num() > 0) Way.Last().Value = Focus;
			Way.Emplace(P, 0);
			Focus = 0;
			Open();
		}
		void Open()
		{
			Fresh = 0;
			bDrag = false;
			if (Page() == EGlPage::Friends) HostAddress = OwnAddress();
			Doomed.Reset();
			First = 0;
			Fill();
			if (!Rows.IsValidIndex(Focus) || !Rows[Focus].Takes()) { Focus = -1; Move(1); }
			Mark = -1;
		}
		/// one page back; the first page of the pause goes back into the game, the main page has nothing behind it
		void Back()
		{
			Leave();
			if (Way.Num() > 1) { Way.Pop(); Focus = Way.Last().Value; Open(); return; }
			if (Root == EGlPage::Pause && Play.IsValid()) Play->Continue();
			else if (Root == EGlPage::Joining && Play.IsValid()) Play->ToMenu();
		}
		/// what was changed in the settings goes to the disk when the page is left, not with every step of a slider
		void Leave()
		{
			if (!bChanged) return;
			bChanged = false;
			FGlChoices& C = FGlChoices::Get();
			C.Name.TrimStartAndEndInline();
			if (C.Name.IsEmpty()) C.Name = TEXT("Player");
			C.Save();
			Remember(TEXT("Address"), Address);
		}
		void Move(int32 Step)
		{
			for (int32 I = Focus + Step, N = 0; N < Rows.Num(); I += Step, ++N)
			{
				const int32 K = Rows.Num() > 0 ? (I % Rows.Num() + Rows.Num()) % Rows.Num() : 0;
				if (Rows[K].Takes()) { Focus = K; return; }
			}
			Focus = FMath::Clamp(Focus, 0, FMath::Max(Rows.Num() - 1, 0));
		}
		/// Enter. The line may be gone after its own work, so the work is taken out first
		void Take()
		{
			if (!Rows.IsValidIndex(Focus) || !Rows[Focus].Takes()) return;
			if (Rows[Focus].Kind == EGlRow::Write) { Move(1); return; }
			if (!Doomed.IsEmpty() && Rows[Focus].Slot == Doomed)
			{
				if (Play.IsValid()) { Play->Erase(Doomed); Saves = Play->Saves(); }
				Doomed.Reset();
				if (Saves.Num() == 0) { Back(); return; }
				Fill();
				return;
			}
			if (Rows[Focus].Kind == EGlRow::Pick) { Change(1); return; }
			const TFunction<void()> Do = Rows[Focus].Do;
			if (Do) Do();
		}
		/// asks whether this saved game shall be deleted
		void Doom(int32 I)
		{
			if (!Rows.IsValidIndex(I) || Rows[I].Slot.IsEmpty()) return;
			Doomed = Rows[I].Slot;
			Fill();
		}
		void Change(int32 Step)
		{
			if (!Rows.IsValidIndex(Focus) || !Rows[Focus].Takes()) return;
			if (Rows[Focus].Kind == EGlRow::Slide) { PutPart(Rows[Focus].Part + Step * Rows[Focus].Step); return; }
			if (Rows[Focus].Kind != EGlRow::Pick) return;
			const TFunction<void(int32)> Turn = Rows[Focus].Turn;
			if (Turn) Turn(Step);
			Fill();
		}
		void PutPart(double Part)
		{
			const FGlRow& Row = Rows[Focus];
			Part = FMath::Clamp(FMath::RoundToDouble(Part / Row.Step) * Row.Step, 0.0, 1.0);
			if (FMath::IsNearlyEqual(Part, Row.Part, 1e-6)) return;
			const TFunction<void(double)> Put = Row.Put;
			if (Put) Put(Part);
			Fill();
		}
		void Slide(double X) { if (Rows[Focus].Kind == EGlRow::Slide) PutPart((X - Left - LabelWide) / SlideWide); }
		void Type(FGlRow& Row, TCHAR C)
		{
			const bool bFits = Row.bAddress ? (FChar::IsAlnum(C) && C < 128) || C == TEXT('.') || C == TEXT(':') || C == TEXT('-') || C == TEXT('[') || C == TEXT(']') : C >= 32 && C != 127 && C != TEXT('{') && C != TEXT('}');
			if (!Row.Text || !bFits || Row.Text->Len() >= Row.Most) return;
			Row.Text->AppendChar(C);
			Written();
		}
		void Written() { bChanged = true; Fill(); }

		FVector2D Point(const FGeometry& Area, const FPointerEvent& Event) const { const FVector2D Size(Area.GetLocalSize()), At(Area.AbsoluteToLocal(Event.GetScreenSpacePosition())); return At / FGlPen::UnitOf(Size); }
		int32 Under(const FVector2D& At) const
		{
			if (At.X < Left - 30) return INDEX_NONE;
			// the line of a saved game is longer: facts and date belong to it
			for (int32 I = 0; I < Rows.Num(); ++I) if (Rows[I].Takes() && Rows[I].High > 0 && At.Y >= Rows[I].Top && At.Y < Rows[I].Top + Rows[I].High && At.X <= Left + (Rows[I].Slot.IsEmpty() ? LabelWide + FieldWide + 60 : 1120.0)) return I;
			return INDEX_NONE;
		}

		// ------------------------------------------------------------------ drawing the lines
		static constexpr double SlideWide = 220;
		void Draw(FGlPen& Pen, double Y, double Seconds) const
		{
			// the settings and the first page can have many lines, and the sentence at the bottom needs its place
			const bool bBad = Page() == EGlPage::Main && Play.IsValid() && !Play->Trouble().IsEmpty(), bFits = Page() != EGlPage::Settings && Page() != EGlPage::Main;
			const double Tall = Page() == EGlPage::Saves ? 44 : bFits ? RowHigh : FMath::Clamp((Pen.H - 176 - (bBad ? 110 : 24) - Y) / FMath::Max(Rows.Num(), 1), 36.0, RowHigh);
			int32 Fit = Rows.Num();
			if (Page() == EGlPage::Saves) Fit = FMath::Max(static_cast<int32>((Pen.H - 176 - 24 - 58 - Y) / Tall), 3);
			First = Rows.Num() <= Fit ? 0 : FMath::Clamp(FMath::Clamp(First, Focus - Fit + 1, Focus), 0, Rows.Num() - Fit);
			for (int32 I = 0; I < Rows.Num(); ++I) if (I < First || I >= First + Fit) const_cast<FGlRow&>(Rows[I]).High = 0;
			if (First + Fit < Rows.Num()) Pen.Text(Left, Y + 14 + Fit * Tall + 14, FString::Printf(TEXT("%d more below"), Rows.Num() - First - Fit), EFont::Regular, 17, Fade(Quiet, .8));
			for (int32 I = 0; I < Rows.Num(); ++I)
			{
				if (I < First || I >= First + Fit) continue;
				FGlRow& Row = const_cast<FGlRow&>(Rows[I]);
				Y += Row.Gap;
				Row.Top = Y;
				if (Row.Kind == EGlRow::Say)
				{
					if (Row.bLarge) { Pen.Text(Left - 2, Y, Row.Label, EFont::Light, 60, White); Y += Row.High = 82; continue; }
					if (Row.Lines.Num() == 0) Row.Lines = Pen.Cut(Row.Label, EFont::Regular, 20, FMath::Min(860.0, Pen.W - Left - 80));
					Row.High = Row.Lines.Num() * 29;
					Pen.Text(Left, Y, Row.Lines, EFont::Regular, 20, 29, Quiet);
					Y += Row.High;
					continue;
				}
				if (Row.Kind == EGlRow::Keys)
				{
					Row.High = 31;
					const auto Caps = [&Pen, Y](double X, const TArray<FString>& All, const FLinearColor& Colour) { for (const FString& K : All) { const bool bSmall = K == TEXT(",") || K == TEXT("."); const double Wide = FMath::Max(Pen.Width(K, EFont::Regular, 18) + 16, 28.0); Pen.Frame(X, Y + 2, Wide, 26, Fade(Colour, .45)); Pen.Text(X + Wide / 2, bSmall ? Y - 8 : Y + 4, K, EFont::Regular, bSmall ? 30 : 18, Colour, .5); X += Wide + 6; } };
					Pen.Text(Left, Y + 3, Row.Label, EFont::Regular, 20, Row.bLarge ? Quiet : White);
					if (Row.bLarge) { Pen.Text(Left + 390, Y + 6, FString(TEXT("Keyboard")), EFont::Regular, 17, Shared.bGamepad ? Fade(Quiet, .7) : Quiet); Pen.Text(Left + 660, Y + 6, FString(TEXT("Gamepad")), EFont::Regular, 17, Shared.bGamepad ? Quiet : Fade(Quiet, .7)); }
					Caps(Left + 390, Row.Caps, Shared.bGamepad ? Fade(White, .6) : White);
					Caps(Left + 660, Row.Pad, Shared.bGamepad ? White : Fade(White, .6));
					Y += Row.High;
					continue;
				}
				Row.High = Tall;
				const bool bMarked = I == Focus;
				const FLinearColor Colour = !Row.bOn ? Fade(Quiet, .45) : bMarked ? White : Fade(White, .66);
				if (bMarked)
				{
					// the red mark glides from line to line
					Mark = Mark < 0 ? Y : Mark + (Y - Mark) * (1 - FMath::Exp(-Seconds * 22));
					Pen.Box(Left - 18, Mark + 9, 3, Tall - 18, Red);
				}
				Pen.Text(Left, Y + 6, Row.Label, EFont::Light, 28, Colour);
				const double X = Left + Row.Wide, Middle = Y + Tall / 2;
				if (Row.Kind == EGlRow::Go) { if (!Row.Value.IsEmpty()) Pen.Text(X, Y + 11, Row.Value, EFont::Regular, 20, !Doomed.IsEmpty() && Row.Slot == Doomed ? White : Quiet); }
				else if (Row.Kind == EGlRow::Pick)
				{
					Pen.Text(X + 26, Y + 8, Row.Value, EFont::Regular, 24, Colour);
					if (bMarked) { const double End = X + 26 + FMath::Max(Pen.Width(Row.Value, EFont::Regular, 24), 110.0) + 18; Arrow(Pen, X + 6, Middle, -1); Arrow(Pen, End, Middle, 1); }
				}
				else if (Row.Kind == EGlRow::Slide)
				{
					Pen.Box(X, Middle, SlideWide, 1.5, Fade(White, .30));
					Pen.Box(X, Middle - .75, SlideWide * Row.Part, 3, Colour);
					Pen.Box(X + SlideWide * Row.Part - 2, Middle - 9, 4, 19, bMarked ? White : Colour);
					Pen.Text(X + SlideWide + 24, Y + 11, Row.Value, EFont::Regular, 20, Colour);
				}
				else if (Row.Kind == EGlRow::Write && Row.Text)
				{
					// an address can be longer than its field: then its end counts
					FString Text = *Row.Text;
					while (Text.Len() > 1 && Pen.Width(Text, EFont::Regular, 24) > FieldWide - 14) Text.RightChopInline(1);
					Pen.Box(X, Y + Tall - 8, FieldWide, 1.5, Fade(White, bMarked ? .8 : .30));
					if (Text.IsEmpty() && !bMarked) Pen.Text(X, Y + 11, Row.Value, EFont::Regular, 20, Fade(Quiet, .7));
					Pen.Text(X, Y + 8, Text, EFont::Regular, 24, Colour);
					if (bMarked && FMath::Fmod(Now(), 1.1) < .6) Pen.Box(X + Pen.Width(Text, EFont::Regular, 24) + 3, Y + 9, 1.5, 28, White);
				}
				Y += Tall;
			}
		}
		static void Arrow(FGlPen& Pen, double X, double Y, double Side)
		{
			const float A = static_cast<float>(X), B = static_cast<float>(X + 6 * Side), C = static_cast<float>(Y);
			Pen.Line({FVector2f(A, C - 7), FVector2f(B, C), FVector2f(A, C + 7)}, White);
		}

		// ------------------------------------------------------------------ what stands on the pages
		static const TCHAR* Name(EGlPage P)
		{
			switch (P)
			{
			case EGlPage::Story: return TEXT("New story");
			case EGlPage::Valley: return TEXT("Open valley");
			case EGlPage::Chapters: return TEXT("Chapters");
			case EGlPage::Friends: return TEXT("Play with friends");
			case EGlPage::Settings: return TEXT("Settings");
			case EGlPage::Credits: return TEXT("Credits");
			case EGlPage::Pause: return TEXT("Pause");
			case EGlPage::Keys: return TEXT("Keys");
			case EGlPage::Saves: return TEXT("Saved games");
			default: return TEXT("Glacier Line");
			}
		}
		FGlRow& Add(EGlRow Kind, const FString& Label, const TCHAR* Help = TEXT(""), double Gap = 0)
		{
			FGlRow& R = Rows.AddDefaulted_GetRef();
			R.Kind = Kind;
			R.Label = Label;
			R.Help = Help;
			R.Gap = Gap;
			return R;
		}
		FGlRow& Go(const TCHAR* Label, const TCHAR* Help, TFunction<void()> Do, double Gap = 0) { FGlRow& R = Add(EGlRow::Go, Label, Help, Gap); R.Do = MoveTemp(Do); return R; }
		FGlRow& Pick(const TCHAR* Label, const TCHAR* Help, const FString& Value, TFunction<void(int32)> Turn) { FGlRow& R = Add(EGlRow::Pick, Label, Help); R.Value = Value; R.Turn = MoveTemp(Turn); return R; }
		FGlRow& Switch(const TCHAR* Label, const TCHAR* Help, bool& bWhat) { bool* const What = &bWhat; return Pick(Label, Help, bWhat ? TEXT("On") : TEXT("Off"), [this, What](int32) { *What = !*What; Changed(); }); }
		/// a number between Low and High in steps of Step
		FGlRow& Slider(const TCHAR* Label, const TCHAR* Help, const FString& Value, double& What, double Low, double High, double Step)
		{
			FGlRow& R = Add(EGlRow::Slide, Label, Help);
			double* const Into = &What;
			R.Value = Value;
			R.Step = Step / (High - Low);
			R.Part = FMath::Clamp((What - Low) / (High - Low), 0.0, 1.0);
			R.Put = [this, Into, Low, High](double T) { *Into = Low + (High - Low) * T; Changed(); };
			return R;
		}
		FGlRow& Write(const TCHAR* Label, const TCHAR* Help, FString& Text, int32 Most, bool bAddress, const TCHAR* Empty) { FGlRow& R = Add(EGlRow::Write, Label, Help); R.Text = &Text; R.Most = Most; R.bAddress = bAddress; R.Value = Empty; return R; }
		void Say(const FString& Text, double Gap = 0) { Add(EGlRow::Say, Text, TEXT(""), Gap); }
		void BackRow(double Gap = 14) { Go(TEXT("Back"), TEXT(""), [this] { Back(); }, Gap); }
		void Changed() { bChanged = true; FGlChoices::Get().Apply(); }

		void Begin(const FGlStart& How)
		{
			Leave();
			if (Play.IsValid()) Play->Begin(How);
		}
		void Start(const TCHAR* Chapter, bool bWith) { FGlStart How; How.Chapter = Chapter; How.bFriends = bWith; Begin(How); }
		void Load(const FString& Slot, bool bWith) { FGlStart How; How.Slot = Slot; How.bFriends = bWith; Begin(How); }
		/// 1: of the story, 2: of the open valley, 0: whatever it is. The copies of friends' games count only if there is nothing else
		const FGlSaved* Newest(int32 Which) const
		{
			const FGlSaved *Own = nullptr, *Any = nullptr;
			for (const FGlSaved& S : Saves)
			{
				if (Which != 0 && (S.Chapter > 0) != (Which == 1)) continue;
				if (!Any || S.When > Any->When) Any = &S;
				if (S.With.IsEmpty() && (!Own || S.When > Own->When)) Own = &S;
			}
			return Own || Which != 0 ? Own : Any;
		}
		static FString Day(const FDateTime& When)
		{
			const FString Date = GlCore::Text(gl::Edition::say(TCHAR_TO_UTF8(*When.ToString(TEXT("%Y-%m-%d"))), true));
			return FString::Printf(TEXT("%s, %02d:%02d"), *Date, When.GetHour(), When.GetMinute());
		}
		static FString Tell(const FGlSaved* S) { return S ? FString::Printf(TEXT("%s: %s. Saved on %s."), *S->Title, *S->Facts, *Day(S->When)) : FString(); }
		void GoOn(const TCHAR* Label, const FGlSaved* S, bool bWith) { if (S) Go(Label, *Tell(S), [this, Slot = S->Slot, bWith] { Load(Slot, bWith); }); }
		static FString Ago(double Seconds)
		{
			const int32 Minutes = FMath::FloorToInt32(Seconds / 60), Hours = Minutes / 60;
			return Minutes < 1 ? FString(TEXT("less than a minute ago")) : Minutes == 1 ? FString(TEXT("a minute ago")) : Minutes < 90 ? FString::Printf(TEXT("%d minutes ago"), Minutes) : FString::Printf(TEXT("%d hours ago"), FMath::Max(Hours, 2));
		}
		void Quit()
		{
			Leave();
			UGlPlay* P = Play.Get();
			if (!P) return;
			UGameInstance* Game = P->GetGameInstance();
			UKismetSystemLibrary::QuitGame(P, Game ? Game->GetFirstLocalPlayerController() : nullptr, EQuitPreference::Quit, false);
		}
		static bool IsFull() { const UGameUserSettings* S = UGameUserSettings::GetGameUserSettings(); return S && S->GetFullscreenMode() != EWindowMode::Windowed; }
		static void TurnFull()
		{
			UGameUserSettings* S = UGameUserSettings::GetGameUserSettings();
			if (!S) return;
			const bool bFull = !IsFull();
			const FIntPoint Desk = S->GetDesktopResolution();
			S->SetFullscreenMode(bFull ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
			// a window as large as the desk would have its frame outside
			if (Desk.X > 0 && Desk.Y > 0) S->SetScreenResolution(bFull ? Desk : FIntPoint(Desk.X * 3 / 4, Desk.Y * 3 / 4));
			S->ApplyResolutionSettings(false);
			S->ConfirmVideoMode();
			S->SaveSettings();
		}
		void NameRow(FGlChoices& C) { Write(TEXT("Your name"), TEXT("Up to 16 letters. The others in the valley see it."), C.Name, 16, false, TEXT("Player")); }
		void FriendsRow() { Pick(TEXT("Friends may join"), UGlPlay::HasCodes() ? TEXT("Friends can come in and leave at any time. They need a code, which stands in the pause menu.") : TEXT("Friends can come in and leave at any time. The page Play with friends shows the address that they need."), bFriends ? TEXT("Yes") : TEXT("No"), [this](int32) { bFriends = !bFriends; }); }

		void KeysRow() { Go(TEXT("Keys"), TEXT("What the hands can do on foot, in the train, in cars and in boats."), [this] { KeysOf = Riding(); Enter(EGlPage::Keys); }); }
		/// 0 on foot, 1 train, 2 car, 3 boat: where the player is now
		int32 Riding() const { const std::string Ride = Play.IsValid() && Play->State() == EGlState::Playing ? Play->Now().words.ride : std::string(); return Ride.empty() ? 0 : Ride == "train" ? 1 : Ride == "car" ? 2 : 3; }
		/// all keys out of the one table that the lessons and the hints use, too (core/gl_teach.h)
		void FillKeys(FGlChoices& C)
		{
			static const TCHAR* const Parts[] = {TEXT("On foot"), TEXT("Train"), TEXT("Car"), TEXT("Boat")};
			KeysOf = FMath::Clamp(KeysOf, 0, 3);
			Pick(TEXT("Where"), TEXT(""), Parts[KeysOf], [this](int32 Step) { KeysOf = (KeysOf + Step + 4) % 4; });
			Add(EGlRow::Keys, FString(), TEXT(""), 6).bLarge = true;
			for (const int32 Part : {KeysOf, 4}) for (const gl::teach::Action& A : gl::teach::actions())
			{
				if (A.part != Part || !A.says[0]) continue;
				FGlRow& R = Add(EGlRow::Keys, GlCore::Text(std::string(A.says)));
				for (const std::string& K : gl::teach::caps(A.id, false)) R.Caps.Add(GlCore::Text(K));
				for (const std::string& K : gl::teach::caps(A.id, true)) R.Pad.Add(GlCore::Text(K));
			}
			FGlRow& Again = Go(TEXT("Tell me again"), TEXT(""), [this] { FGlChoices::Get().Learned.Reset(); bChanged = true; Fill(); }, 10);
			Again.bOn = !C.Learned.IsEmpty();
			Again.Value = Again.bOn ? TEXT("The game shows every key again when you need it") : TEXT("Every key is shown when you need it");
			BackRow(0);
		}

		void Fill()
		{
			Filled = Now();
			Rows.Reset();
			FGlChoices& C = FGlChoices::Get();
			switch (Page())
			{
			case EGlPage::Main:
			{
				if (const FGlLost Lost = Play.IsValid() ? Play->Lost() : FGlLost(); !Lost.Host.IsEmpty())
				{
					if (!Lost.Slot.IsEmpty()) Go(TEXT("Go on as the host"), *FString::Printf(TEXT("Your computer has kept the game of %s. From now on it leads the game, and the others can come to you."), *Lost.Host), [this, Slot = Lost.Slot] { Load(Slot, true); });
					if (!Lost.Address.IsEmpty()) Go(*(TEXT("Try to go back to ") + Lost.Host), TEXT("Perhaps only the line was broken."), [this, To = Lost.Address] { FGlStart How; How.Address = To; Begin(How); });
				}
				const FGlSaved *Story = Newest(1), *Open = Newest(2);
				GoOn(Open ? TEXT("Continue the story") : TEXT("Continue"), Story, false);
				GoOn(Story ? TEXT("Continue in the valley") : TEXT("Continue"), Open, false);
				if (Saves.Num() > 0) Go(TEXT("Saved games"), TEXT("Every game that was saved, also those of your friends that you have played in."), [this] { Enter(EGlPage::Saves); });
				Go(TEXT("New story"), TEXT("Seven chapters, one day, alone or with friends."), [this] { Enter(EGlPage::Story); });
				Go(TEXT("Chapters"), TEXT("Play a part of the story again."), [this] { Enter(EGlPage::Chapters); });
				Go(TEXT("Open valley"), TEXT("Every place and every vehicle, without a goal. Play the story first: the letters in the mail bag tell how it ends."), [this] { Enter(EGlPage::Valley); });
				Go(TEXT("Play with friends"), TEXT("Let others into your valley, or go to theirs."), [this] { Enter(EGlPage::Friends); });
				Go(TEXT("Settings"), TEXT("Mouse, sound, picture."), [this] { Enter(EGlPage::Settings); });
				Go(TEXT("Credits"), TEXT("Where the pictures and the mountains come from."), [this] { Enter(EGlPage::Credits); });
				Go(TEXT("Quit"), TEXT(""), [this] { Quit(); });
				break;
			}
			case EGlPage::Story:
				NameRow(C);
				FriendsRow();
				Go(TEXT("Begin"), TEXT("Early morning, a train, and a watch that should not exist."), [this] { Start(TEXT("c1"), bFriends); }, 14);
				BackRow(0);
				break;
			case EGlPage::Valley:
				NameRow(C);
				FriendsRow();
				Go(TEXT("Begin"), TEXT("Go wherever you like. Trains, cars and boats are waiting."), [this] { Start(TEXT(""), bFriends); }, 14);
				BackRow(0);
				break;
			case EGlPage::Chapters:
			{
				const std::shared_ptr<const gl::Valley> Valley = Play.IsValid() ? Play->Valley() : nullptr;
				const int32 All = Valley ? static_cast<int32>(Valley->story.chapters.size()) : 0, Most = Reached(All);
				if (All == 0) Say(TEXT("The story has not been read yet."));
				for (int32 I = 0; I < All; ++I)
				{
					const gl::Chapter& Chapter = Valley->story.chapters[static_cast<std::size_t>(I)];
					const FString Id = GlCore::Text(Chapter.id);
					const bool bOn = I < Most;
					FGlRow& R = Go(*FString::Printf(TEXT("%d   %s"), I + 1, bOn ? *GlCore::Text(Chapter.title) : TEXT("Not reached yet")), TEXT("Starts at the beginning of this chapter."), [this, Id] { Start(*Id, bFriends); });
					R.bOn = bOn;
				}
				if (Most < All) Go(TEXT("Open all chapters"), TEXT("A chapter opens when you reach it. If you do not mind knowing what comes later, this opens all of them."), [this] { Remember(TEXT("AllChapters"), TEXT("1")); Focus = 0; Fill(); }, 14);
				FriendsRow();
				BackRow();
				break;
			}
			case EGlPage::Friends:
			{
				const bool bCodes = UGlPlay::HasCodes();
				NameRow(C);
				Say(TEXT("They come to you"), 14);
				Go(TEXT("New story together"), TEXT("Your computer leads the game. Up to seven friends come along, as Mira, Tomas, Aylin or somebody from the train."), [this] { Start(TEXT("c1"), true); });
				GoOn(TEXT("Go on together"), Newest(0), true);
				Go(TEXT("Open valley together"), TEXT("Your computer leads the game."), [this] { Start(TEXT(""), true); });
				if (bCodes) Say(TEXT("When the game has begun, press Esc: there stands a code. Your friends type it below on their computers, wherever they are."), 6);
				else Say(HostAddress.IsEmpty() ? FString(TEXT("This computer has no network at the moment.")) : FString::Printf(TEXT("Your address in this house is %s. Friends in the same network type it below on their computer. Friends outside need your address in the internet, and in your router the port 7777 (UDP) must be open and lead to this computer."), *HostAddress), 6);
				Say(TEXT("You go to them"), 22);
				if (bCodes) Write(TEXT("Code"), TEXT("The eight signs from the pause menu of your friend. An address works here, too."), Address, 64, true, TEXT("K7QF-2MXA"));
				else Write(TEXT("Address"), TEXT("The address that your friend sees on this page, for example 192.168.1.20."), Address, 64, true, TEXT("192.168.1.20"));
				FGlRow& R = Go(TEXT("Join"), TEXT("The valley of your friend has to be running already."), [this] { FGlStart How; How.Address = Address.TrimStartAndEnd(); Remember(TEXT("Address"), How.Address); if (!How.Address.IsEmpty()) Begin(How); });
				R.bOn = !Address.IsEmpty();
				BackRow();
				break;
			}
			case EGlPage::Settings:
			{
				static const TCHAR* const Steps[] = {TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Very high")};
				static const TCHAR* const About[] = {TEXT("For weak computers. Fewer plants and simple light."), TEXT("Good light, a shorter view of the small plants."), TEXT("Nearly everything, for a strong graphics card."), TEXT("Everything as it was made. Needs a very strong graphics card.")};
				const int32 Q = FMath::Clamp(C.Quality, 0, 3);
				NameRow(C);
				Slider(TEXT("Mouse speed"), TEXT("How far the head turns when the hand moves."), FString::Printf(TEXT("%.1f"), C.Mouse), C.Mouse, .2, 3, .1);
				Switch(TEXT("Mouse upside down"), TEXT("On: pull the mouse towards you to look up."), C.bInvert);
				Slider(TEXT("Volume"), TEXT("Everything that can be heard."), FString::Printf(TEXT("%d"), FMath::RoundToInt32(C.Volume * 100)), C.Volume, 0, 1, .05);
				Slider(TEXT("Music"), TEXT("Only the music."), FString::Printf(TEXT("%d"), FMath::RoundToInt32(C.Music * 100)), C.Music, 0, 1, .05);
				Slider(TEXT("Angle of view"), TEXT("A wide angle shows more at the sides and makes everything smaller."), FString::Printf(TEXT("%d\u00b0"), FMath::RoundToInt32(C.Fov)), C.Fov, 60, 100, 2);
				Slider(TEXT("Shaking"), TEXT("How much the picture shakes in trains, cars and boats, and with every step. Zero is easier for the stomach."), FString::Printf(TEXT("%d"), FMath::RoundToInt32(C.Shake * 100)), C.Shake, 0, 1, .1);
				Slider(TEXT("Vibration"), TEXT("How strongly the gamepad shakes in the hands."), FString::Printf(TEXT("%d"), FMath::RoundToInt32(C.Vibration * 100)), C.Vibration, 0, 1, .1);
				Switch(TEXT("View follows the road"), TEXT("At the wheel of a car or a boat you look ahead again when you leave the view alone."), C.bFollow);
				Switch(TEXT("Stop when away"), TEXT("On: when you look at another window, the world waits for you. With friends it always goes on."), C.bStop);
				Switch(TEXT("Subtitles"), TEXT("What people say, written at the bottom of the picture."), C.bSubtitles);
				Switch(TEXT("Instruments"), TEXT("Speed and levers while you drive."), C.bInstruments);
				Pick(TEXT("Quality"), About[Q], Steps[Q], [this](int32 Step) { FGlChoices& S = FGlChoices::Get(); S.Quality = (FMath::Clamp(S.Quality, 0, 3) + Step + 4) % 4; Changed(); });
				Pick(TEXT("Full screen"), TEXT("Off: the game runs in a window."), IsFull() ? TEXT("On") : TEXT("Off"), [](int32) { TurnFull(); });
				KeysRow();
				BackRow();
				break;
			}
			case EGlPage::Keys: FillKeys(C); break;
			case EGlPage::Saves:
				FriendsRow();
				for (int32 I = 0; I < Saves.Num(); ++I)
				{
					const FGlSaved& S = Saves[I];
					const bool bAsk = S.Slot == Doomed;
					FGlRow& R = Go(*S.Title, bAsk ? TEXT("Deleted games cannot be brought back.") : S.With.IsEmpty() ? TEXT("Go on where this game was saved. Del or the right mouse button deletes it.") : *FString::Printf(TEXT("You played this in the game of %s. If you go on here, it is your own game. Del or the right mouse button deletes it."), *S.With), [this, Slot = S.Slot] { Load(Slot, bFriends); }, I == 0 ? 14 : 0);
					R.Slot = S.Slot;
					R.Wide = 580;
					R.Value = bAsk ? FString(TEXT("Delete this game?")) : S.Facts + TEXT("      ") + Day(S.When);
				}
				BackRow(0);
				break;
			case EGlPage::Credits:
				Say(TEXT("Glacier Line: The Lost Carriage. The valley, the railway and the story are invented. All persons are invented too."));
				Say(TEXT("Stone, wood, metal, bark and plants are scans from Poly Haven (polyhaven.com), given to everybody under the licence CC0 1.0. Thank you."), 16);
				Say(TEXT("The heights of the mountains come from the laser scans of the 3D Elevation Program of the U.S. Geological Survey."), 16);
				Say(TEXT("Contains modified Copernicus Sentinel data 2020 and 2022."), 16);
				Say(TEXT("The printed map and two pictures in the train show land from the Copernicus DEM, \u00a9 DLR e.V. 2010 to 2014 and \u00a9 Airbus Defence and Space GmbH 2014 to 2018, provided under Copernicus by the European Union and ESA, all rights reserved."), 16);
				Say(TEXT("The people begin with body shapes, skins, teeth and shoes of the MakeHuman community (makehumancommunity.org), given to everybody under the licence CC0 1.0. Their faces, hair and clothes were made for this game. Nobody of them is a real person."), 16);
				Say(TEXT("How they move was recorded from real people. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."), 16);
				Say(TEXT("The voices were made with the speech model Kokoro 82M by hexgrad (Apache License 2.0). They belong to nobody."), 16);
				Say(TEXT("The music was written for this game. It is played on recordings of real instruments: VSCO 2 Community Edition by Versilian Studios, Versilian Community Sample Library by Sam Gossner and the cello of Karoryfer Samples and bigcat, played by Kamila Borowiak (all CC0 1.0), MuseScore General by S. Christian Collins and Fluid R3 GM by Frank Wen (both MIT license)."), 16);
				Say(TEXT("The small cars begin with the free demo car by Mike Pan from the Blender project."), 16);
				Say(TEXT("The stars and the Milky Way come from d3-celestial, copyright 2015 Olaf Frohn, all rights reserved. The licences of the stars and of the instruments lie in the folder Data of the game."), 16);
				Say(TEXT("Glacier Line uses the Unreal\u00ae Engine. Unreal\u00ae is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal\u00ae Engine, Copyright 1998 to 2026, Epic Games, Inc. All rights reserved."), 16);
				BackRow(26);
				break;
			case EGlPage::Pause:
			{
				if (const FString Why = Play.IsValid() ? Play->StoppedBecause() : FString(); !Why.IsEmpty()) Say(Why);
				Go(TEXT("Go on"), TEXT(""), [this] { if (Play.IsValid()) Play->Continue(); }, Play.IsValid() && !Play->StoppedBecause().IsEmpty() ? 14 : 0);
				Go(TEXT("Settings"), TEXT("Mouse, sound, picture."), [this] { Enter(EGlPage::Settings); });
				KeysRow();
				const bool bFresh = Now() - SavedAt < 2.5, bGuest = Play.IsValid() && !Play->IsHost();
				FGlRow& S = Go(TEXT("Save"), bGuest ? TEXT("Only the computer that leads the game can save.") : TEXT("The game also saves by itself: in the story at every safe place, in the open valley after every letter and every five minutes."), [this] { if (Play.IsValid()) { Play->SaveNow(); SavedAt = Now(); Fill(); } });
				S.bOn = !bGuest;
				const double Since = Play.IsValid() ? Play->SavedAgo() : -1;
				S.Value = bFresh ? FString(TEXT("Saved")) : bGuest ? (Since < 0 ? FString(TEXT("Your friend's computer saves")) : TEXT("You have a copy, saved ") + Ago(Since)) : Since < 0 ? FString(TEXT("Not saved yet")) : TEXT("Last saved ") + Ago(Since);
				Go(TEXT("Back to the menu"), bGuest ? TEXT("The others go on without you.") : TEXT("The game is saved first."), [this] { Leave(); if (!Play.IsValid()) return; Play->ToMenu(); });
				Go(TEXT("Quit"), bGuest ? TEXT("The others go on without you.") : TEXT("The game is saved first."), [this] { if (Play.IsValid() && Play->IsHost()) Play->SaveNow(); Quit(); });
				if (Play.IsValid())
				{
					if (const FString Code = Play->Code(); !Code.IsEmpty())
					{
						Say(TEXT("The code for your friends"), 26);
						Add(EGlRow::Say, Code).bLarge = true;
						Go(TEXT("Copy the code"), TEXT("Your friends type it on the page Play with friends."), [this] { if (Play.IsValid()) { FPlatformApplicationMisc::ClipboardCopy(*Play->Code()); CopiedAt = Now(); Fill(); } }).Value = Now() - CopiedAt < 2.5 ? TEXT("Copied") : TEXT("");
					}
					else if (const FString News = Play->CodeNews(); !News.IsEmpty()) Say(News, 26);
					const TArray<FString> With = Play->Friends();
					if (With.Num() > 0) { Say(TEXT("In the valley with you"), 26); Say(FString::Join(With, TEXT(", ")), 4); }
				}
				break;
			}
			case EGlPage::Joining: Go(TEXT("Back to the menu"), TEXT(""), [this] { Back(); }); break;
			default: break;
			}
			Focus = FMath::Clamp(Focus, 0, FMath::Max(Rows.Num() - 1, 0));
		}
	};

	// ------------------------------------------------------------------ keys while the game runs
	/// Hears every key before the game does. It only takes the few that belong to the screen while an answer is wanted or a letter is open
	class FGlEar : public IInputProcessor
	{
	public:
		virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
		virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override
		{
			const FKey K = Event.GetKey();
			Shared.bGamepad = K.IsGamepadKey();
			const TSharedPtr<SGlWords> Words = Shared.Words.Pin();
			if (!Words.IsValid() || (Words->Answers() == 0 && !Words->HasPage())) return false;
			if (K == EKeys::Up || K == EKeys::Gamepad_DPad_Up) { Words->Turn(-1); return true; }
			if (K == EKeys::Down || K == EKeys::Gamepad_DPad_Down) { Words->Turn(1); return true; }
			if (Words->Answers() > 0 && (K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom)) { if (!Event.IsRepeat()) { Shared.Answer = Words->Chosen(); Shared.AnswerUntil = Now() + .15; } return true; }
			return false;
		}
		virtual bool HandleAnalogInputEvent(FSlateApplication&, const FAnalogInputEvent& Event) override { if (FMath::Abs(Event.GetAnalogValue()) > .35f && Event.GetKey().IsGamepadKey()) Shared.bGamepad = true; return false; }
		virtual bool HandleMouseMoveEvent(FSlateApplication&, const FPointerEvent& Event) override { if (Event.GetCursorDelta().SizeSquared() > 4) Shared.bGamepad = false; return false; }
		virtual bool HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent&) override { Shared.bGamepad = false; return false; }
		virtual bool HandleMouseWheelOrGestureEvent(FSlateApplication&, const FPointerEvent& Wheel, const FPointerEvent*) override
		{
			const TSharedPtr<SGlWords> Words = Shared.Words.Pin();
			if (!Words.IsValid() || Wheel.GetWheelDelta() == 0 || (Words->Answers() == 0 && !Words->HasPage())) return false;
			Words->Turn(Wheel.GetWheelDelta() > 0 ? -1 : 1);
			return true;
		}
	};

	/// both together
	class SGlScreen : public SCompoundWidget
	{
	public:
		SLATE_BEGIN_ARGS(SGlScreen) {}
		SLATE_END_ARGS()

		void Construct(const FArguments&, UGlPlay* Play)
		{
			SetVisibility(EVisibility::SelfHitTestInvisible);
			SetCanTick(true);
			ForceVolatile(true);
			const TSharedRef<SGlWords> Words = SNew(SGlWords, Play);
			Menu = SNew(SGlMenu, Play);
			ChildSlot
			[
				SNew(SOverlay)
				+ SOverlay::Slot()[Words]
				+ SOverlay::Slot()[Menu.ToSharedRef()]
			];
			Shared.Words = Words;
			Shared.Menu = Menu;
			Shared.Answer = 0;
			Ear = MakeShared<FGlEar>();
			FSlateApplication::Get().RegisterInputPreProcessor(Ear);
		}
		virtual ~SGlScreen() override { if (FSlateApplication::IsInitialized() && Ear.IsValid()) FSlateApplication::Get().UnregisterInputPreProcessor(Ear); }

		virtual void Tick(const FGeometry& Area, const double Time, const float Seconds) override
		{
			SCompoundWidget::Tick(Area, Time, Seconds);
			Menu->Follow();
		}

	private:
		TSharedPtr<SGlMenu> Menu;
		TSharedPtr<FGlEar> Ear;
	};
}

namespace GlHud
{
	TSharedRef<SWidget> Make(UGlPlay* Play) { return SNew(SGlScreen, Play); }

	bool WantsMouse() { const TSharedPtr<SGlMenu> Menu = Shared.Menu.Pin(); return Menu.IsValid() && Menu->IsOpen(); }
	bool Escape() { const TSharedPtr<SGlMenu> Menu = Shared.Menu.Pin(); return Menu.IsValid() && Menu->Escape(); }
	int32 Answer() { return Now() < Shared.AnswerUntil ? Shared.Answer : 0; }
	bool Gamepad() { return Shared.bGamepad; }
}
