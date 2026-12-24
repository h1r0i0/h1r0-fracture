#include "../Source/Fracture/AI/HumanPatrol.h"
#include "../Source/Fracture/Combat/HitScan.h"

// Drive combat with integer timestamps at different update rates. The guard
// loses sight midway and must reacquire before finishing the encounter.
constexpr int PlayEncounter(int Hz)
{
    using namespace Fracture;
    FHumanPatrol Guard;
    FWeaponState Rifle(30, 30, 0, 100);
    FHitPoints Patrol(100), Player(100);
    for (int Frame = 0; Frame <= 4 * Hz; ++Frame)
    {
        const int Ms = Frame * 1000 / Hz;
        const bool Seen = Ms < 600 || Ms >= 1600;
        const auto Order = Guard.Update(Ms, {Seen, true, {0, 500, 165}});
        if (!Order.WantsShot) continue;
        if (!Seen || Ms < 350 || (Ms >= 1600 && Ms < 1950)) return 1;
        const auto Shot = FireAt(Ms, Rifle, Patrol, Player, 25,
                                 [] { return ETraceResult::Target; });
        if (Shot == EShotResult::Rejected) continue;
        if (!Guard.ConfirmShot()) return 2;
        if (Shot == EShotResult::Kill)
            return Ms >= 1950 && Rifle.Magazine() == 26 ? 0 : 3;
    }
    return 4;
}
static_assert(PlayEncounter(60) == 0);

int main()
{
    for (int Hz = 24; Hz <= 240; ++Hz)
    {
        const int Error = PlayEncounter(Hz);
        if (Error) return Error;
    }
    return 0;
}
