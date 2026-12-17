#define DFC_BUILD_DLL
#include "dfc_physics.hpp"
#include <algorithm>
#include <cmath>

static double clamp_val(double v, double lo, double hi) {
    return std::max(lo, std::min(hi, v));
}

extern "C" {

DFC_API DfcBiomechanicsOutput dfc_evaluate_biomechanics(const DfcFighterInput* in_data) {
    DfcBiomechanicsOutput out{};
    if (!in_data) {
        out.strike_power_mult = 1.0;
        out.grapple_force_mult = 1.0;
        out.mobility_score = 70.0;
        out.movement_speed_mult = 1.0;
        out.anim_speed_mult = 1.0;
        out.o2_drain_mult = 1.0;
        out.chin_durability_mult = 1.0;
        out.reflex_mult = 1.0;
        out.hitstop_frames = 3;
        out.injury_risk_pct = 5;
        return out;
    }

    const double muscle_diff = in_data->muscle_pct - 38.0;
    const double excess_muscle = std::max(0.0, in_data->muscle_pct - 43.0);
    const double excess_fat = std::max(0.0, in_data->body_fat_pct - 14.5);
    const double lean_bonus = std::max(0.0, 14.0 - in_data->body_fat_pct) * 0.8;

    out.strike_power_mult = clamp_val(1.0 + muscle_diff * 0.017, 0.72, 1.42);
    out.grapple_force_mult = clamp_val(
        1.0 + muscle_diff * 0.018 + (in_data->weight_kg - 75.0) * 0.0025,
        0.74,
        1.45
    );
    out.o2_drain_mult = clamp_val(
        1.0 + std::max(0.0, muscle_diff) * 0.025 + excess_muscle * 0.018 + excess_fat * 0.015 - (in_data->cardio_stat - 40) * 0.003,
        0.74,
        1.75
    );

    const double cardio_mobility_gain = (in_data->cardio_stat - 35) * 0.38 + (in_data->speed_stat - 35) * 0.32;
    const double bulk_stiffness_penalty = excess_muscle * 3.15 + excess_fat * 2.1;
    const double rest_penalty = std::max(0.0, 60.0 - in_data->rest_pct) * 0.35;
    out.mobility_score = clamp_val(72.0 + cardio_mobility_gain + lean_bonus - bulk_stiffness_penalty - rest_penalty, 18.0, 100.0);

    out.movement_speed_mult = clamp_val(0.66 + (out.mobility_score / 100.0) * 0.62, 0.65, 1.32);
    out.anim_speed_mult = clamp_val(0.74 + (out.mobility_score / 100.0) * 0.48 - excess_muscle * 0.012, 0.70, 1.24);

    const double cut_ratio = (in_data->natural_weight_kg > 1.0)
        ? (in_data->natural_weight_kg - in_data->weight_kg) / in_data->natural_weight_kg
        : 0.0;
    double chin = 1.0;
    if (cut_ratio > 0.08 || in_data->body_fat_pct < 7.5) {
        chin -= 0.17;
    } else if (in_data->body_fat_pct >= 11.5 && in_data->body_fat_pct <= 16.5) {
        chin += 0.05;
    }
    if (in_data->rest_pct < 55.0) {
        chin -= (55.0 - in_data->rest_pct) * 0.0025;
    }
    out.chin_durability_mult = clamp_val(chin, 0.65, 1.20);

    double reflex = 1.0;
    if (in_data->rest_pct < 60.0) {
        reflex -= ((60.0 - in_data->rest_pct) / 60.0) * 0.25;
    } else if (in_data->rest_pct >= 90.0 && in_data->cns_fatigue <= 20.0) {
        reflex += 0.08;
    }
    if (in_data->cns_fatigue >= 58.0) {
        reflex -= 0.14;
    }
    out.reflex_mult = clamp_val(reflex, 0.65, 1.20);

    out.hitstop_frames = out.strike_power_mult >= 1.18 ? 6 : (out.strike_power_mult >= 1.05 ? 4 : 3);
    out.injury_risk_pct = static_cast<int>(
        clamp_val(std::round((100.0 - in_data->rest_pct) * 0.35 + in_data->cns_fatigue * 0.46 + excess_muscle * 0.6), 2.0, 72.0)
    );
    return out;
}

DFC_API double dfc_compute_strike_damage(
    double base_damage,
    int attacker_striking,
    double attacker_power_mult,
    double attacker_stamina_ratio,
    double defender_mobility_score,
    double defender_reflex_mult
) {
    const double raw = base_damage * (0.75 + attacker_striking / 130.0) * attacker_power_mult *
                       (0.62 + clamp_val(attacker_stamina_ratio, 0.2, 1.0) * 0.45);
    const double slip_mitigation = 1.0 - clamp_val((defender_mobility_score - 50.0) * 0.003 * defender_reflex_mult, 0.0, 0.22);
    return std::max(2.0, raw * slip_mitigation);
}

DFC_API DfcStrikeImpulseOutput dfc_solve_strike_impulse(
    double base_damage,
    double attacker_weight_kg,
    double attacker_power_mult,
    double attacker_anim_speed,
    double defender_weight_kg,
    double defender_chin_mult,
    double defender_mobility_score,
    int is_kick_or_knee
) {
    DfcStrikeImpulseOutput res{};
    const double limb_mass_ratio = is_kick_or_knee ? 0.175 : 0.078;
    const double effective_mass = clamp_val(attacker_weight_kg * limb_mass_ratio, 3.0, 26.0);
    const double impact_vel = (is_kick_or_knee ? 14.5 : 10.8) * clamp_val(attacker_anim_speed, 0.65, 1.35);
    const double momentum = effective_mass * impact_vel * attacker_power_mult;

    const double def_mass = std::max(50.0, defender_weight_kg);
    const double slip_mit = 1.0 - clamp_val((defender_mobility_score - 45.0) * 0.0032, 0.0, 0.25);

    res.knockback_meters = clamp_val((momentum / (def_mass * 2.4)) * slip_mit, 0.05, 0.72);
    res.head_snap_deg = clamp_val((momentum / (def_mass * 0.095)) * slip_mit / std::max(0.6, defender_chin_mult), 8.0, 48.0);
    res.effective_damage = std::max(2.5, base_damage * attacker_power_mult * slip_mit * (0.88 + effective_mass / 65.0));
    res.stun_probability = clamp_val((res.effective_damage / 42.0) / std::max(0.62, defender_chin_mult), 0.03, 0.88);
    res.hitstop_frames = res.effective_damage >= 24.0 ? 6 : (res.effective_damage >= 14.0 ? 4 : 3);
    return res;
}

DFC_API DfcSpringState dfc_step_spring_damper(
    DfcSpringState state,
    double target,
    double stiffness,
    double damping_ratio,
    double dt_sec
) {
    const double dt = clamp_val(dt_sec, 0.0001, 0.05);
    const double k = std::max(1.0, stiffness);
    const double omega = std::sqrt(k);
    const double c = 2.0 * clamp_val(damping_ratio, 0.1, 2.0) * omega;

    // Semi-implicit Euler integration (unconditionally smooth & fast for 60/120fps!)
    const double accel = -k * (state.position - target) - c * state.velocity;
    DfcSpringState next{};
    next.velocity = state.velocity + accel * dt;
    next.position = state.position + next.velocity * dt;
    return next;
}

DFC_API DfcGrappleExchangeOutput dfc_solve_grapple_exchange(
    double atk_weight_kg,
    int atk_height_cm,
    int atk_wrestling,
    int atk_grappling,
    double atk_grapple_force,
    double def_weight_kg,
    int def_height_cm,
    int def_wrestling,
    double def_mobility_score,
    double def_stamina_ratio
) {
    DfcGrappleExchangeOutput out{};
    // Lower center of gravity gives real wrestling takedown leverage!
    const double cog_leverage = clamp_val((def_height_cm - atk_height_cm) * 0.005, -0.08, 0.12);
    const double mass_ratio = clamp_val(atk_weight_kg / std::max(52.0, def_weight_kg), 0.72, 1.35);
    const double skill_edge = (atk_wrestling - def_wrestling) * 0.0075;
    const double def_fatigue_pen = (1.0 - clamp_val(def_stamina_ratio, 0.1, 1.0)) * 0.24;
    const double sprawl_defense = (def_mobility_score - 50.0) * 0.003;

    out.takedown_success_prob = clamp_val(
        0.48 + skill_edge + cog_leverage + (atk_grapple_force - 1.0) * 0.35 + (mass_ratio - 1.0) * 0.22 + def_fatigue_pen - sprawl_defense,
        0.12,
        0.92
    );
    out.slam_peak_height_m = clamp_val(1.12 + (atk_grapple_force - 0.85) * 0.55 + (mass_ratio - 1.0) * 0.25, 0.95, 1.56);
    out.submission_torque = clamp_val(atk_grappling * 0.78 * atk_grapple_force + def_fatigue_pen * 45.0, 15.0, 100.0);

    if (out.takedown_success_prob < 0.36) {
        out.dominant_outcome = 0; // Sprawl stuffed!
    } else if (out.submission_torque >= 72.0 && atk_grappling >= atk_wrestling + 6) {
        out.dominant_outcome = 3; // Deep submission lock!
    } else if (out.slam_peak_height_m >= 1.34) {
        out.dominant_outcome = 2; // High-arc Suplex / Slam!
    } else {
        out.dominant_outcome = 1; // Clean Double/Single-Leg takedown!
    }
    return out;
}

DFC_API double dfc_compute_grapple_exertion_mult(
    double rest_pct,
    double cns_fatigue,
    double muscle_pct,
    double body_fat_pct,
    double weight_kg,
    double natural_weight_kg
) {
    // Unrested, over-bulked, or obese fighters burn stamina drastically faster in grappling/clinch!
    const double rest_def = std::max(0.0, 75.0 - rest_pct) / 75.0 * 0.50;
    const double cns_tax = std::max(0.0, cns_fatigue - 45.0) / 55.0 * 0.25;
    const double bulk_tax = std::max(0.0, muscle_pct - 43.0) * 0.045 + std::max(0.0, weight_kg - natural_weight_kg - 8.0) * 0.015;
    const double fat_tax = std::max(0.0, body_fat_pct - 18.5) * 0.055;
    return clamp_val(1.0 + rest_def + cns_tax + bulk_tax + fat_tax, 1.0, 2.55);
}

DFC_API DfcExtraEffortOutput dfc_evaluate_extra_effort(
    double player_power,
    double opponent_power,
    double player_stamina_ratio,
    int is_grappling
) {
    DfcExtraEffortOutput out{};
    if (player_stamina_ratio <= 0.22) {
        out.accuracy_bonus = 0.0;
        out.damage_mult = 1.0;
        out.stamina_burn_mult = 1.0;
        out.counter_exposure_mult = 1.15;
        return out;
    }
    // Opponent-scaled: Pushing Extra Effort against a stronger champion yields diminishing returns & high exposure!
    const double power_gap = std::max(0.0, opponent_power - player_power);
    const double gap_scale = clamp_val(1.0 - power_gap * 0.032, 0.25, 1.0);
    out.accuracy_bonus = 0.14 * gap_scale;
    out.damage_mult = 1.0 + 0.26 * gap_scale;
    out.stamina_burn_mult = is_grappling ? 2.25 : 1.85;
    out.counter_exposure_mult = 1.18 + (1.0 - gap_scale) * 0.28;
    return out;
}

}
