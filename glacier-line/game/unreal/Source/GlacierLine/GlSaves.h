// Where the game keeps what belongs to the player: saved games and choices lie in the folder of the Windows user (AppData/Local/GlacierLine/Saved), the same one for every kind of build.
// So they are still there when somebody unpacks a newer game or starts it from the editor. What an older game has left in its own folder is taken over once. Game thread only.
#pragma once

#include "CoreMinimal.h"

namespace GlSaves
{
	/// the folder of the saved games, without a / at its end
	FString Folder();

	/// Small things that are remembered, in choices.txt beside the saved games. Get: false and V stays as it is when nobody has written it yet. A value of an older game is found in GameUserSettings.ini
	bool Get(const TCHAR* Section, const TCHAR* Key, FString& V);
	bool Get(const TCHAR* Section, const TCHAR* Key, double& V, double Least, double Most);
	bool Get(const TCHAR* Section, const TCHAR* Key, bool& V);
	void Set(const TCHAR* Section, const TCHAR* Key, const FString& V);
	void Set(const TCHAR* Section, const TCHAR* Key, double V);
	void Set(const TCHAR* Section, const TCHAR* Key, bool V);
	/// writes them to the disk, if something is new
	void Flush();
}
