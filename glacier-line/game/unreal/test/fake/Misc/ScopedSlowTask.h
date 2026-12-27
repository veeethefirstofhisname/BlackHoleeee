// Core: Misc/ScopedSlowTask.h
#pragma once
#include "Internationalization/Text.h"
/// the progress bar of the editor
class CORE_API FScopedSlowTask { public: FScopedSlowTask(float InAmountOfWork, const FText& InDefaultMessage = FText(), bool bInEnabled = true); ~FScopedSlowTask(); void MakeDialog(bool bShowCancelButton = false, bool bAllowInPIE = false); void EnterProgressFrame(float ExpectedWorkThisFrame = 1.f, const FText& Text = FText()); bool ShouldCancel() const { return false; } float TotalAmountOfWork, CompletedWork = 0.f, CurrentFrameScope = 0.f; private: FScopedSlowTask(const FScopedSlowTask&) = delete; FText Default; };
