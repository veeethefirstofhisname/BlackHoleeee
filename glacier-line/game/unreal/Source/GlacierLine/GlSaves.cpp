#include "GlSaves.h"

#include "GlacierLine.h"
#include "GlCore.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	/// the finished game of the engine keeps its things there anyway, the other builds in their project
	FString Home()
	{
		static const FString Where = []
		{
			const FString Project = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()), User = FPlatformProcess::UserSettingsDir();
			FString Path = User.IsEmpty() ? Project : FPaths::ConvertRelativePathToFull(User / TEXT("GlacierLine") / TEXT("Saved"));
			FPaths::NormalizeDirectoryName(Path);
			return Path;
		}();
		return Where;
	}

	/// without it a game that was taken over would only have a wrong date
	template <class T> void Date(T& Disk, const TCHAR* File, const FDateTime& When) { if constexpr (requires { Disk.SetTimeStamp(File, When); }) Disk.SetTimeStamp(File, When); }

	/// once: a game that the player deletes later must not come back. The old ones stay where they are
	void TakeOver(const FString& New)
	{
		IFileManager& Disk = IFileManager::Get();
		const FString Old = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Games")), Done = Old / TEXT("taken_over.log");
		if (FPaths::IsSamePath(Old, New) || !Disk.DirectoryExists(*Old) || Disk.FileExists(*Done)) return;
		TArray<FString> Found;
		Disk.FindFiles(Found, *(Old / TEXT("*.*")), true, false);
		int32 Many = 0;
		Disk.MakeDirectory(*New, true);
		for (const FString& File : Found)
		{
			const FString From = Old / File, To = New / File;
			if (!File.EndsWith(TEXT(".txt")) || Disk.FileExists(*To)) continue;
			TArray<uint8> Bytes;
			const FDateTime When = Disk.GetTimeStamp(*From);
			if (!FFileHelper::LoadFileToArray(Bytes, *From, FILEREAD_Silent) || !FFileHelper::SaveArrayToFile(Bytes, *To)) continue;
			Date(Disk, *To, When);                            // the menu shows when a game was saved
			++Many;
		}
		FFileHelper::SaveStringToFile(FString(TEXT("The saved games are now in the folder of the user.\n")), *Done, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		UE_LOG(LogGlacierLine, Display, TEXT("saved games: %d files taken over from %s"), Many, *Old);
	}

	struct FNotes
	{
		TMap<FString, FString> All;
		bool bNew = false;
		FString File = Home() / TEXT("choices.txt");
		FNotes()
		{
			TArray<FString> Lines;
			FString Text;
			if (!IFileManager::Get().FileExists(*File) || !FFileHelper::LoadFileToString(Text, *File)) return;
			Text.ParseIntoArrayLines(Lines);
			for (const FString& Line : Lines) { int32 At = INDEX_NONE; if (Line.FindChar(TEXT('='), At) && At > 0) All.Add(Line.Left(At), Line.Mid(At + 1)); }
		}
	};
	FNotes& Notes() { static FNotes One; return One; }
	FString Whole(const TCHAR* Section, const TCHAR* Key) { return FString(Section) + TEXT(".") + Key; }
}

FString GlSaves::Folder()
{
	static const FString Where = [] { const FString Path = Home() / TEXT("Games"); TakeOver(Path); return Path; }();
	return Where;
}

bool GlSaves::Get(const TCHAR* Section, const TCHAR* Key, FString& V)
{
	if (const FString* Found = Notes().All.Find(Whole(Section, Key))) { V = *Found; return true; }
	return GConfig && GConfig->GetString(Section, Key, V, GGameUserSettingsIni);
}
bool GlSaves::Get(const TCHAR* Section, const TCHAR* Key, double& V, double Least, double Most)
{
	FString Text;
	if (!Get(Section, Key, Text) || Text.IsEmpty()) return false;
	const double Number = FCString::Atod(*Text);
	if (!FMath::IsFinite(Number)) return false;
	V = FMath::Clamp(Number, Least, Most);
	return true;
}
bool GlSaves::Get(const TCHAR* Section, const TCHAR* Key, bool& V)
{
	FString Text;
	if (!Get(Section, Key, Text) || Text.IsEmpty()) return false;
	V = Text.ToBool();
	return true;
}
void GlSaves::Set(const TCHAR* Section, const TCHAR* Key, const FString& V)
{
	const FString Name = Whole(Section, Key), Line = V.Replace(TEXT("\n"), TEXT(" ")).Replace(TEXT("\r"), TEXT(""));
	FNotes& N = Notes();
	const FString* Found = N.All.Find(Name);
	if (Found && *Found == Line) return;
	N.All.Add(Name, Line);
	N.bNew = true;
}
void GlSaves::Set(const TCHAR* Section, const TCHAR* Key, double V) { Set(Section, Key, FString::Printf(TEXT("%.6f"), V)); }
void GlSaves::Set(const TCHAR* Section, const TCHAR* Key, bool V) { Set(Section, Key, FString(V ? TEXT("True") : TEXT("False"))); }
void GlSaves::Flush()
{
	FNotes& N = Notes();
	if (!N.bNew) return;
	FString Text;
	for (const TPair<FString, FString>& One : N.All) Text += One.Key + TEXT("=") + One.Value + TEXT("\n");
	IFileManager& Disk = IFileManager::Get();
	Disk.MakeDirectory(*Home(), true);
	const FString Fresh = N.File + TEXT(".new");
	if (FFileHelper::SaveStringToFile(Text, *Fresh, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) && Disk.Move(*N.File, *Fresh)) N.bNew = false;
	else UE_LOG(LogGlacierLine, Error, TEXT("choices: cannot write %s"), *N.File);
}
