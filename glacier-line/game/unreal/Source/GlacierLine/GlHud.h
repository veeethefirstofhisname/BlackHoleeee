// Everything that is written on the screen: words and instruments in the game, the loading picture, the menu. Plain Slate, no assets.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SWidget.h"

class UGlPlay;

namespace GlHud
{
	/// one widget for the whole viewport, with the menu in it. It may live longer than Play. In the game it never takes the mouse
	TSharedRef<SWidget> Make(UGlPlay* Play);
	/// the menu is on the screen: show the mouse and let it go. The menu takes the focus of the keys by itself and gives it back to the game
	bool WantsMouse();
	/// key Esc or the menu button of the gamepad: true if the menu used it. In the game it opens the pause menu by itself
	bool Escape();
	/// 1 to 9 for a moment after the player has chosen the marked answer (arrows or mouse wheel, then Enter or the lower button of the gamepad), otherwise 0.
	/// The keys 1 to 9 are not in here: whoever fills gl::Hands reads them and adds this
	int32 Answer();
	/// the last thing the player touched was a gamepad: hints name its buttons
	bool Gamepad();
}
