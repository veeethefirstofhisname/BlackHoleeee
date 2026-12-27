// Sockets: IPAddress.h
#pragma once
#include "CoreMinimal.h"
class SOCKETS_API FInternetAddr : public TSharedFromThis<FInternetAddr> { public: virtual ~FInternetAddr() {} virtual FString ToString(bool bAppendPort) const { return bAppendPort ? FString::Printf(TEXT("%s:%d"), *FakeText, FakePort) : FakeText; } virtual bool IsValid() const { return true; } virtual int32 GetPort() const { return FakePort; } virtual void SetPort(int32 InPort) { FakePort = InPort; } virtual void SetIp(const TCHAR* InAddr, bool& bIsValid) { FakeText = InAddr; bIsValid = true; } FString FakeText = TEXT("192.168.178.20"); int32 FakePort = 0; };
