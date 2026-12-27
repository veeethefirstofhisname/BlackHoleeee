// Core: HAL/PlatformFileManager.h
#pragma once
#include "GenericPlatform/GenericPlatformFile.h"
class FPlatformFileManager { public: IPlatformFile& GetPlatformFile() { return IPlatformFile::GetPlatformPhysical(); } CORE_API static FPlatformFileManager& Get(); };
