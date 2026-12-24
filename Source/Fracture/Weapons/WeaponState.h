#pragma once

namespace Fracture
{
enum class EWeaponAction { Ready, Inspect, Reload, Sprint };

// Caller supplies monotonic gameplay time in milliseconds. A montage must
// retain its original ticket so a delayed notify cannot affect a new action.
class FWeaponState
{
public:
    constexpr FWeaponState(int Capacity, int Loaded, int Reserve, int IntervalMs)
        : Size(Capacity), Rounds(Loaded), Spare(Reserve), Interval(IntervalMs) {}

    constexpr bool IsValid() const
    {
        return Size > 0 && Rounds >= 0 && Rounds <= Size && Spare >= 0 && Interval > 0;
    }
    constexpr int Magazine() const { return Rounds; }
    constexpr int Reserve() const { return Spare; }
    constexpr EWeaponAction Action() const { return Current; }

    constexpr void SetSprinting(bool Enabled)
    {
        if (Enabled && Current != EWeaponAction::Sprint)
            Begin(EWeaponAction::Sprint);
        else if (!Enabled && Current == EWeaponAction::Sprint)
            End(Ticket);
    }

    constexpr unsigned Begin(EWeaponAction Requested)
    {
        if (!IsValid() || Requested == EWeaponAction::Ready || Current == Requested)
            return 0;
        if (Requested != EWeaponAction::Sprint && Current != EWeaponAction::Ready
            && Current != EWeaponAction::Inspect)
            return 0;
        if (Requested == EWeaponAction::Reload && (Spare == 0 || Rounds == Size))
            return 0;
        Current = Requested;
        Committed = false;
        if (++Ticket == 0)
            ++Ticket;
        return Ticket;
    }

    constexpr bool CommitMagazine(unsigned Id)
    {
        if (Current != EWeaponAction::Reload || Ticket != Id || Committed)
            return false;
        const int Missing = Size - Rounds;
        const int Transfer = Spare < Missing ? Spare : Missing;
        Rounds += Transfer;
        Spare -= Transfer;
        Committed = true;
        return true;
    }

    constexpr bool End(unsigned Id)
    {
        if (Current == EWeaponAction::Ready || Id != Ticket)
            return false;
        Current = EWeaponAction::Ready;
        return true;
    }

    constexpr bool TryFire(long long NowMs)
    {
        if (!IsValid() || NowMs < 0 || Rounds == 0 ||
            (Current != EWeaponAction::Ready && Current != EWeaponAction::Inspect) ||
            (LastShot >= 0 && NowMs - LastShot < Interval))
            return false;
        Current = EWeaponAction::Ready;
        LastShot = NowMs;
        --Rounds;
        return true;
    }

private:
    int Size, Rounds, Spare, Interval;
    long long LastShot = -1;
    unsigned Ticket = 0;
    EWeaponAction Current = EWeaponAction::Ready;
    bool Committed = false;
};
}
