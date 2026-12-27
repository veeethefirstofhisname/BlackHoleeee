// Core: Misc/OutputDeviceRedirector.h
#pragma once
#include "Misc/OutputDevice.h"
class CORE_API FOutputDeviceRedirector final : public FOutputDevice { public: static FOutputDeviceRedirector* Get(); virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override; void Flush() {} };
