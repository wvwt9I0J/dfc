#pragma once

#ifdef _WIN32
  #ifdef DFC_BUILD_DLL
    #define DFC_API __declspec(dllexport)
  #else
    #define DFC_API __declspec(dllimport)
  #endif
#else
  #define DFC_API
#endif

extern "C" {

struct DfcFighterInput {
    int height_cm;
    double natural_weight_kg;
    double weight_kg;
    double muscle_pct;
    double body_fat_pct;
    double rest_pct;
    double cns_fatigue;
    int cardio_stat;
    int speed_stat;
};

struct DfcBiomechanicsOutput {
    double strike_power_mult;
    double grapple_force_mult;
    double mobility_score;        // 0..100: Kardiyo artırır, aşırı kas (>43%) ve yağ düşürür!
    double movement_speed_mult;   // 0.65..1.35: Hız ve kaçış çarpanı
    double anim_speed_mult;       // 0.70..1.25: Aşırı kaslı dövüşçü daha ağır sallanır
    double o2_drain_mult;         // Kas-Oksijen Vergisi
    double chin_durability_mult;  // Aşırı diyet/su kesimi çeneyi zayıflatır
    double reflex_mult;           // Dinlenme & CNS refleks çarpanı
    int hitstop_frames;           // Spider-Verse / BREKEKEKEX ağır darbe donması (3..6)
    int injury_risk_pct;
};

struct DfcStrikeImpulseOutput {
    double knockback_meters;      // Gerçekçi fiziksel geri itme mesafesi
    double head_snap_deg;         // Kafa geri savrulma açısı (derece)
    double effective_damage;      // Kütle + momentum + kaçış sönümlü hasar
    double stun_probability;      // 0..1 sarsılma / knockdown olasılığı
    int hitstop_frames;           // 2..7 kare darbe dondurması
};

struct DfcSpringState {
    double position;
    double velocity;
};

struct DfcGrappleExchangeOutput {
    double takedown_success_prob; // 0..1 yere alma / suplex başarı olasılığı
    double slam_peak_height_m;    // Kaldırma / slam tepe yüksekliği (metre)
    double submission_torque;     // Kilit torku (0..100)
    int dominant_outcome;         // 0=sprawl_stuffed, 1=takedown_landed, 2=high_slam, 3=submission_deep
};

DFC_API DfcBiomechanicsOutput dfc_evaluate_biomechanics(const DfcFighterInput* in_data);

DFC_API double dfc_compute_strike_damage(
    double base_damage,
    int attacker_striking,
    double attacker_power_mult,
    double attacker_stamina_ratio,
    double defender_mobility_score,
    double defender_reflex_mult
);

DFC_API DfcStrikeImpulseOutput dfc_solve_strike_impulse(
    double base_damage,
    double attacker_weight_kg,
    double attacker_power_mult,
    double attacker_anim_speed,
    double defender_weight_kg,
    double defender_chin_mult,
    double defender_mobility_score,
    int is_kick_or_knee
);

DFC_API DfcSpringState dfc_step_spring_damper(
    DfcSpringState state,
    double target,
    double stiffness,
    double damping_ratio,
    double dt_sec
);

struct DfcExtraEffortOutput {
    double accuracy_bonus;
    double damage_mult;
    double stamina_burn_mult;
    double counter_exposure_mult;
};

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
);

DFC_API double dfc_compute_grapple_exertion_mult(
    double rest_pct,
    double cns_fatigue,
    double muscle_pct,
    double body_fat_pct,
    double weight_kg,
    double natural_weight_kg
);

DFC_API DfcExtraEffortOutput dfc_evaluate_extra_effort(
    double player_power,
    double opponent_power,
    double player_stamina_ratio,
    int is_grappling
);

}
