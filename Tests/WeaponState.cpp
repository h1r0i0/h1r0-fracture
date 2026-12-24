#include "../Source/Fracture/Weapons/WeaponState.h"

using namespace Fracture;
using Action = EWeaponAction;

constexpr bool CheckFire()
{
    FWeaponState Gun(30, 3, 0, 100);
    const auto Inspect = Gun.Begin(Action::Inspect);
    return Inspect && Gun.TryFire(0) && !Gun.End(Inspect)
        && Gun.Action() == Action::Ready && !Gun.TryFire(99)
        && Gun.TryFire(100) && !Gun.TryFire(90) && Gun.TryFire(200)
        && !Gun.TryFire(300) && !Gun.Begin(Action::Reload) && Gun.Magazine() == 0;
}

constexpr bool CheckInterruption()
{
    FWeaponState Gun(30, 4, 7, 100);
    const auto First = Gun.Begin(Action::Reload);
    if (!First || Gun.TryFire(0) || Gun.Begin(Action::Reload)) return false;
    const auto Sprint = Gun.Begin(Action::Sprint);
    if (!Sprint || Gun.TryFire(0) || Gun.Begin(Action::Inspect) || !Gun.End(Sprint)) return false;
    const auto Second = Gun.Begin(Action::Reload);
    if (!Second || Gun.End(First) || Gun.CommitMagazine(First) || Gun.Magazine() != 4) return false;
    if (!Gun.CommitMagazine(Second) || Gun.CommitMagazine(Second)) return false;
    return Gun.Begin(Action::Sprint) && !Gun.End(Second)
        && Gun.Magazine() == 11 && Gun.Reserve() == 0;
}

constexpr bool CheckTransfer()
{
    for (int Loaded = 0; Loaded <= 30; ++Loaded)
    for (int Reserve = 0; Reserve <= 90; ++Reserve)
    {
        FWeaponState Gun(30, Loaded, Reserve, 100);
        const auto Id = Gun.Begin(Action::Reload);
        if ((Id != 0) != (Loaded < 30 && Reserve > 0)) return false;
        if (Id && (!Gun.CommitMagazine(Id) || !Gun.End(Id))) return false;
        if (!Gun.IsValid() || Gun.Magazine() + Gun.Reserve() != Loaded + Reserve
            || (Gun.Magazine() < 30 && Gun.Reserve() > 0)) return false;
    }
    return true;
}
static_assert(CheckFire());
static_assert(CheckInterruption());
static_assert(CheckTransfer());
static_assert(!FWeaponState(0, 0, 5, 100).IsValid());
static_assert(!FWeaponState(30, 31, 5, 100).TryFire(0));
static_assert(!FWeaponState(30, 1, -1, 100).IsValid());
static_assert(!FWeaponState(30, 1, 1, 0).IsValid());

constexpr bool CheckInspectToReload()
{
    for (int Loaded = 0; Loaded < 30; ++Loaded)
    {
        FWeaponState Gun(30, Loaded, 30, 100);
        const auto Inspect = Gun.Begin(Action::Inspect);
        const auto Reload = Gun.Begin(Action::Reload);
        if (!Inspect || !Reload || Gun.End(Inspect) || Gun.CommitMagazine(Inspect)
            || Gun.Action() != Action::Reload || Gun.Magazine() != Loaded
            || !Gun.CommitMagazine(Reload) || !Gun.End(Reload)
            || Gun.Magazine() != 30 || Gun.Reserve() != Loaded) return false;
    }
    return true;
}
static_assert(CheckInspectToReload());
