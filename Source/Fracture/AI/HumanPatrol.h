#pragma once

namespace Fracture
{
enum class EGuardMode { Patrol, Acquire, Engage, Search, Dead };

struct FGuardPoint
{
    float X = 0, Y = 0, Z = 0;
};

struct FGuardObservation
{
    // Both traces must be fresh. Sight includes the perception cone and range.
    bool SeesPlayer = false;
    bool ClearFromMuzzle = false;
    FGuardPoint ObservedPosition;
};

struct FGuardOrder
{
    EGuardMode Mode;
    FGuardPoint Focus;
    bool WantsShot;
};

struct FGuardTiming
{
    int AcquireMs = 350;
    int MemoryMs = 4000;
    int BurstPauseMs = 850;
    int BurstSize = 3;
};

class FHumanPatrol
{
public:
    constexpr explicit FHumanPatrol(FGuardTiming Settings = {}) : Timing(Settings) {}

    constexpr void Kill()
    {
        Mode = EGuardMode::Dead;
        LastKnown = {};
    }

    // Call once per gameplay update. Consume the request through the weapon
    // component, then acknowledge only a shot that actually left the weapon.
    constexpr FGuardOrder Update(long long NowMs, const FGuardObservation& Input)
    {
        Pending = false;
        if (Mode == EGuardMode::Dead || NowMs < 0 || NowMs < LastUpdate)
            return {Mode, LastKnown, false};
        LastUpdate = NowMs;
        if (!Input.SeesPlayer)
        {
            if (Mode != EGuardMode::Patrol && NowMs - LastSeen < Timing.MemoryMs)
                Mode = EGuardMode::Search;
            else
            {
                Mode = EGuardMode::Patrol;
                LastKnown = {};
            }
            return {Mode, LastKnown, false};
        }
        if (Mode == EGuardMode::Patrol || Mode == EGuardMode::Search)
        {
            Mode = EGuardMode::Acquire;
            FirstSeen = NowMs;
        }
        LastSeen = NowMs;
        LastKnown = Input.ObservedPosition;
        if (NowMs - FirstSeen >= Timing.AcquireMs)
            Mode = EGuardMode::Engage;
        if (BurstEnded >= 0 && NowMs - BurstEnded >= Timing.BurstPauseMs)
            BurstEnded = -1;
        Pending = Mode == EGuardMode::Engage && Input.ClearFromMuzzle &&
                  BurstEnded < 0 && Timing.BurstSize > 0;
        return {Mode, LastKnown, Pending};
    }

    constexpr bool ConfirmShot()
    {
        if (!Pending || Mode != EGuardMode::Engage)
            return false;
        Pending = false;
        if (++Shots >= Timing.BurstSize)
        {
            BurstEnded = LastUpdate;
            Shots = 0;
        }
        return true;
    }

private:
    FGuardTiming Timing;
    EGuardMode Mode = EGuardMode::Patrol;
    FGuardPoint LastKnown;
    long long FirstSeen = 0, LastSeen = 0, LastUpdate = -1, BurstEnded = -1;
    int Shots = 0;
    bool Pending = false;
};
}
