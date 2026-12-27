// Sockets: SocketSubsystem.h
#pragma once
#include "CoreMinimal.h"
#include "IPAddress.h"
#include "Misc/OutputDeviceRedirector.h"
class FSocket;
#define PLATFORM_SOCKETSUBSYSTEM FName(TEXT("WINDOWS"))
class SOCKETS_API ISocketSubsystem { public: static ISocketSubsystem* Get(const FName& SubsystemName = NAME_None); virtual ~ISocketSubsystem() {} virtual bool GetHostName(FString& HostName) = 0; virtual TSharedRef<FInternetAddr> CreateInternetAddr() = 0; virtual TSharedRef<FInternetAddr> GetLocalHostAddr(FOutputDevice& Out, bool& bCanBindAll) = 0; virtual bool GetLocalAdapterAddresses(TArray<TSharedPtr<FInternetAddr>>& OutAddresses) = 0; };
