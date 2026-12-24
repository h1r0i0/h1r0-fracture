#include "../Source/Fracture/AI/HumanPatrol.h"
#include "../Source/Fracture/Character/FirstPerson.h"
#include "../Source/Fracture/Combat/HitScan.h"

namespace
{
using namespace Fracture;

constexpr bool CheckRange()
{
    FHitPoints Player(100), Enemy(100);
    FWeaponState Rifle(30, 2, 3, 100), PatrolGun(30, 30, 0, 100);
    FHumanPatrol Patrol;
    FControlInput Input;
    Input.Sprint = true;
    Input.Forward = 1;
    int Traces = 0;
    auto Clear = [&]() { ++Traces; return ETraceResult::Target; };
    auto Obstacle = [&]() { ++Traces; return ETraceResult::Blocked; };
    const FGuardObservation Visible{true, true, {0,500,165}};
    Patrol.Update(0, Visible);
    ResolveControls(Input, Rifle);
    if (FireAt(0, Rifle, Player, Enemy, 40, Clear) != EShotResult::Rejected ||
        Rifle.Magazine() != 2 || Traces) return false;
    Input.Aim = true;
    if (!ResolveControls(Input, Rifle).Aiming) return false;
    if (FireAt(100, Rifle, Player, Enemy, 40, Obstacle) != EShotResult::Obstructed ||
        Enemy.Value() != 100 || Rifle.Magazine() != 1) return false;
    if (FireAt(200, Rifle, Player, Enemy, 40, Clear) != EShotResult::Hit) return false;
    const auto Reload = Rifle.Begin(EWeaponAction::Reload);
    if (!Reload || FireAt(300, Rifle, Player, Enemy, 40, Clear) != EShotResult::Rejected)
        return false;
    if (!Patrol.Update(350, Visible).WantsShot ||
        FireAt(350, PatrolGun, Enemy, Player, 25, Clear) != EShotResult::Hit ||
        !Patrol.ConfirmShot() || Player.Value() != 75) return false;
    if (Patrol.Update(450, {}).WantsShot || !Rifle.CommitMagazine(Reload) ||
        !Rifle.End(Reload)) return false;
    if (FireAt(1000, Rifle, Player, Enemy, 40, Clear) != EShotResult::Hit ||
        FireAt(1100, Rifle, Player, Enemy, 40, Clear) != EShotResult::Kill)
        return false;
    Patrol.Kill();
    return !Patrol.Update(1500, Visible).WantsShot && !Enemy.Alive() &&
           Enemy.Apply(1) == EDamageResult::Ignored &&
           FireAt(1500, PatrolGun, Enemy, Player, 25, Clear) == EShotResult::Rejected &&
           PatrolGun.Magazine() == 29 && Rifle.Magazine() == 1 && Traces == 5;
}

constexpr bool CheckPlayerDeath()
{
    FHitPoints Player(100), Enemy(100);
    FWeaponState Gun(30, 30, 0, 100);
    auto Hit = [] { return ETraceResult::Target; };
    auto Miss = [] { return ETraceResult::ClearMiss; };
    if (Player.Apply(-10) != EDamageResult::Ignored || Player.Value() != 100 ||
        FireAt(0, Gun, Player, Player, 10, Hit) != EShotResult::Rejected ||
        FireAt(0, Gun, Player, Enemy, 10, Miss) != EShotResult::Miss ||
        Enemy.Value() != 100) return false;
    return Player.Apply(200) == EDamageResult::Killed && Player.Value() == 0 &&
           FireAt(100, Gun, Player, Enemy, 10, Hit) == EShotResult::Rejected &&
           Gun.Magazine() == 29;
}
static_assert(CheckRange());
static_assert(CheckPlayerDeath());
}
