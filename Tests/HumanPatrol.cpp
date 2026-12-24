#include "../Source/Fracture/AI/HumanPatrol.h"
#include "../Source/Fracture/Weapons/WeaponState.h"

using namespace Fracture;
constexpr FGuardObservation Visible{true, true, {500, 0, 165}};
constexpr FGuardObservation Hidden{false, true, {900, 0, 75}};
constexpr FGuardObservation Blocked{true, false, {500, 0, 165}};

constexpr bool CheckCover()
{
    FHumanPatrol Guard;
    if (Guard.Update(0, Hidden).Mode != EGuardMode::Patrol ||
        Guard.Update(1, Visible).Mode != EGuardMode::Acquire ||
        Guard.Update(350, Visible).WantsShot ||
        Guard.Update(351, Blocked).WantsShot || Guard.ConfirmShot()) return false;
    if (!Guard.Update(352, Visible).WantsShot) return false;
    const auto Search = Guard.Update(353, Hidden);
    if (Search.Mode != EGuardMode::Search || Search.WantsShot ||
        Search.Focus.X != 500 || Guard.ConfirmShot()) return false;
    if (Guard.Update(354, Visible).WantsShot ||
        !Guard.Update(704, Visible).WantsShot) return false;
    if (Guard.Update(4703, Hidden).Mode != EGuardMode::Search) return false;
    const auto Return = Guard.Update(4704, Hidden);
    return Return.Mode == EGuardMode::Patrol && Return.Focus.X == 0;
}

constexpr bool CheckBurst()
{
    FWeaponState Rifle(30, 4, 0, 100);
    FHumanPatrol Guard;
    for (int Ms = 0; Ms <= 1400; ++Ms)
    {
        const bool Fired = Guard.Update(Ms, Visible).WantsShot && Rifle.TryFire(Ms);
        if (Fired != (Ms == 350 || Ms == 450 || Ms == 550 || Ms == 1400))
            return false;
        if (Fired && (!Guard.ConfirmShot() || Guard.ConfirmShot())) return false;
    }
    if (Rifle.Magazine() != 0 || Guard.Update(100, Visible).WantsShot) return false;
    Guard.Update(1500, Visible);
    Guard.Kill();
    return !Guard.ConfirmShot() && Guard.Update(1600, Visible).Mode == EGuardMode::Dead
           && !Guard.Update(2000, Visible).WantsShot;
}
static_assert(CheckCover());
static_assert(CheckBurst());
