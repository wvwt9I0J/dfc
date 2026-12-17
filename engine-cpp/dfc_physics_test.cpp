#include "dfc_physics.hpp"
#include <cassert>
#include <cmath>
#include <iostream>

int main() {
    DfcFighterInput balanced{180, 75.6, 75.6, 38.0, 13.0, 95.0, 10.0, 55, 55};
    DfcFighterInput heavy_bulk{180, 75.6, 89.2, 51.5, 14.0, 90.0, 15.0, 45, 50};
    DfcFighterInput cardio_lean{180, 75.6, 71.0, 37.5, 8.5, 96.0, 8.0, 82, 78};

    auto b_bal = dfc_evaluate_biomechanics(&balanced);
    auto b_bulk = dfc_evaluate_biomechanics(&heavy_bulk);
    auto b_cardio = dfc_evaluate_biomechanics(&cardio_lean);

    assert(b_bulk.strike_power_mult > b_bal.strike_power_mult);
    assert(b_bulk.mobility_score < b_bal.mobility_score);
    assert(b_bulk.anim_speed_mult < b_bal.anim_speed_mult);
    assert(b_cardio.mobility_score > b_bal.mobility_score);

    // v5.0 Strike Impulse & Knockback Solver verification
    auto imp_punch = dfc_solve_strike_impulse(14.0, 84.0, b_bulk.strike_power_mult, b_bulk.anim_speed_mult, 75.0, 1.0, 60.0, 0);
    auto imp_kick = dfc_solve_strike_impulse(22.0, 84.0, b_bulk.strike_power_mult, b_bulk.anim_speed_mult, 75.0, 0.85, 55.0, 1);
    assert(imp_kick.knockback_meters > imp_punch.knockback_meters);
    assert(imp_kick.head_snap_deg > imp_punch.head_snap_deg);
    assert(imp_kick.hitstop_frames >= 4);

    // v5.0 Critically-Damped Spring-Damper Hit-Recoil Solver verification
    DfcSpringState sp{0.0, 8.5};
    for (int i = 0; i < 90; ++i) {
        sp = dfc_step_spring_damper(sp, 0.0, 140.0, 0.85, 1.0 / 60.0);
    }
    assert(std::abs(sp.position) < 0.05);

    // v5.0 Paired Grapple Exchange Leverage Solver verification
    auto grp_wrestler = dfc_solve_grapple_exchange(82.0, 175, 86, 74, 1.22, 77.0, 186, 54, 62.0, 0.55);
    auto grp_sprawl = dfc_solve_grapple_exchange(72.0, 184, 42, 40, 0.90, 82.0, 176, 88, 86.0, 0.95);
    assert(grp_wrestler.takedown_success_prob > 0.70);
    assert(grp_sprawl.takedown_success_prob < 0.36);
    assert(grp_sprawl.dominant_outcome == 0);

    // v6.0 Grappling Exertion & Opponent-Scaled Extra Effort verification
    double g_fresh = dfc_compute_grapple_exertion_mult(95.0, 10.0, 38.0, 12.0, 75.6, 75.6);
    double g_obese_tired = dfc_compute_grapple_exertion_mult(30.0, 75.0, 50.0, 26.0, 102.0, 78.0);
    assert(g_obese_tired > g_fresh + 0.9);

    auto ee_even = dfc_evaluate_extra_effort(65.0, 65.0, 0.85, 0);
    auto ee_outclassed = dfc_evaluate_extra_effort(42.0, 82.0, 0.85, 1);
    assert(ee_even.damage_mult > ee_outclassed.damage_mult);
    assert(ee_outclassed.counter_exposure_mult > ee_even.counter_exposure_mult);
    assert(ee_outclassed.stamina_burn_mult > ee_even.stamina_burn_mult);

    std::cout << "CPP_PHYSICS_TESTS_PASS"
              << "|BAL_MOB=" << b_bal.mobility_score
              << "|BULK_MOB=" << b_bulk.mobility_score
              << "|CARDIO_MOB=" << b_cardio.mobility_score
              << "|KICK_KB=" << imp_kick.knockback_meters
              << "|TD_PROB=" << grp_wrestler.takedown_success_prob
              << "|GRP_EXERT=" << g_obese_tired
              << std::endl;
    return 0;
}
