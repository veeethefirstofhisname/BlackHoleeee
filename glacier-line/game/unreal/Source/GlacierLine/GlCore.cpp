#include "GlCore.h"

#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Serialization/Archive.h"
#include "Templates/UniquePtr.h"

namespace
{
	/// Folder/<Before><Name>.<Before><Name>: package and object, as LoadObject wants it
	FString Whole(const FString& Folder, const FString& Asset) { return Folder + TEXT("/") + Asset + TEXT(".") + Asset; }

	bool ReadFile(const FString& Path, std::vector<std::uint8_t>& Out)
	{
		const TUniquePtr<FArchive> In(IFileManager::Get().CreateFileReader(*Path, FILEREAD_Silent));
		if (!In) return false;
		const int64 Size = In->TotalSize();
		// a folder can be opened on some systems and then says nonsense
		if (Size < 0 || Size > MAX_int32) return false;
		Out.resize(static_cast<std::size_t>(Size));
		if (Size > 0) In->Serialize(Out.data(), Size);
		if (!In->IsError()) return true;
		Out.clear();
		return false;
	}
}

namespace GlCore
{
	// The matrix of a model has the columns -left, forward, up. D R D with D = diag(1, -1, 1) turns y round twice: every axis is mirrored (Way), and the second one changes its sign as a whole.
	// Unreal writes the axes as rows.
	FTransform Transform(const gl::Pose& At, double Size)
	{
		// sums of the rules leave a hair of an error in the length of the axes, and the engine complains about that
		const FMatrix Turn(Way(-At.left).GetSafeNormal(), Way(-At.forward).GetSafeNormal(), Way(At.up).GetSafeNormal(), FVector::ZeroVector);
		return FTransform(FQuat(Turn), Place(At.at), FVector(Size));
	}

	FMatrix Matrix(const float* M, const gl::V3& At)
	{
		const auto Axis = [M](int32 K, double Sign) { return FVector(Sign * M[K], -Sign * M[4 + K], Sign * M[8 + K]); };
		const auto Row = [M, &At](int32 K) { return double(M[K]) * At.x + double(M[K + 1]) * At.y + double(M[K + 2]) * At.z + double(M[K + 3]); };
		return FMatrix(Axis(0, 1), Axis(1, -1), Axis(2, 1), Place(gl::V3(Row(0), Row(4), Row(8))));
	}

	// Yaw 0 looks along +y of the rules, that is -y in Unreal: -90 degrees there. All three grow in the same sense in both worlds
	FRotator Look(double Yaw, double Pitch, double Roll)
	{
		constexpr double Degrees = 180 / gl::kPi;
		return FRotator(Pitch * Degrees, Yaw * Degrees - 90, Roll * Degrees);
	}

	FString Text(const std::string& Utf8) { return FString(UTF8_TO_TCHAR(Utf8.c_str())); }

	std::string Text(const FString& T) { return std::string(TCHAR_TO_UTF8(*T)); }

	bool Read(const std::string& Name, std::vector<std::uint8_t>& Out)
	{
		const FString File = Text(Name);
#if WITH_EDITOR
		// first the repository itself: whoever changes a text of the story there sees it at the next start, without the copy that gl_setup.py makes for the finished game
		for (const TCHAR* Part : { TEXT("data"), TEXT("story"), TEXT("sounds"), TEXT("looks"), TEXT("models") })
			if (ReadFile(FPaths::ProjectDir() / TEXT("..") / Part / File, Out)) return true;
#endif
		return ReadFile(FPaths::ProjectContentDir() / TEXT("Data") / File, Out);
	}

	gl::Files Files() { return [](const std::string& Name, std::vector<std::uint8_t>& Out) { return Read(Name, Out); }; }

	FString Clean(const std::string& Name)
	{
		FString Out = Text(Name);
		for (TCHAR& C : Out.GetCharArray())
		{
			const bool bGood = C == TEXT('\0') || (C >= TEXT('0') && C <= TEXT('9')) || (C >= TEXT('A') && C <= TEXT('Z')) || (C >= TEXT('a') && C <= TEXT('z')) || C == TEXT('_');
			if (!bGood) C = C == TEXT('-') ? TEXT('m') : TEXT('_');
		}
		return Out;
	}

	FString Model(const std::string& Name)
	{
		const std::size_t Slash = Name.rfind('/');
		return Whole(TEXT("/Game/World/Models/") + (Slash == std::string::npos ? FString(TEXT("one")) : Text(Name.substr(0, Slash))), TEXT("SM_") + Clean(Name));
	}

	FString Look(const std::string& Lib, const std::string& Slot)
	{
		// a slot with a colour, paint#aabbcc, becomes paint__aabbcc
		std::string Both = Lib + "__";
		for (const char C : Slot) { if (C == '#') Both += "__"; else Both += C; }
		return Whole(TEXT("/Game/World/Looks"), TEXT("MI_") + Clean(Both));
	}

	FString Picture(const std::string& Id) { return Whole(TEXT("/Game/World/Pictures"), TEXT("T_") + Clean(Id)); }

	FString Sound(const std::string& Name) { return Whole(TEXT("/Game/World/Sounds"), TEXT("S_") + Clean(Name)); }
}
