using System.Runtime.InteropServices;

namespace DfcUnity
{
    [StructLayout(LayoutKind.Sequential)]
    public struct DfcFighterInput
    {
        public int height_cm;
        public double natural_weight_kg;
        public double weight_kg;
        public double muscle_pct;
        public double body_fat_pct;
        public double rest_pct;
        public double cns_fatigue;
        public int cardio_stat;
        public int speed_stat;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct DfcBiomechanicsOutput
    {
        public double strike_power_mult;
        public double grapple_force_mult;
        public double mobility_score;
        public double movement_speed_mult;
        public double anim_speed_mult;
        public double o2_drain_mult;
        public double chin_durability_mult;
        public double reflex_mult;
        public int hitstop_frames;
        public int injury_risk_pct;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct DfcStrikeImpulseOutput
    {
        public double knockback_meters;
        public double head_snap_deg;
        public double effective_damage;
        public double stun_probability;
        public int hitstop_frames;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct DfcSpringState
    {
        public double position;
        public double velocity;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct DfcGrappleExchangeOutput
    {
        public double takedown_success_prob;
        public double slam_peak_height_m;
        public double submission_torque;
        public int dominant_outcome;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct DfcExtraEffortOutput
    {
        public double accuracy_bonus;
        public double damage_mult;
        public double stamina_burn_mult;
        public double counter_exposure_mult;
    }

    /// <summary>
    /// Unity 6 C# <-> Derlenmiş Yerel C++20 (dfc_physics.dll v5.0) Fizik & Kinetik Köprüsü
    /// </summary>
    public static class DfcNativePhysicsBridge
    {
        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern DfcBiomechanicsOutput dfc_evaluate_biomechanics(ref DfcFighterInput input);

        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern double dfc_compute_strike_damage(
            double baseDamage,
            int attackerStriking,
            double attackerPowerMult,
            double attackerStaminaRatio,
            double defenderMobilityScore,
            double defenderReflexMult
        );

        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern DfcStrikeImpulseOutput dfc_solve_strike_impulse(
            double baseDamage,
            double attackerWeightKg,
            double attackerPowerMult,
            double attackerAnimSpeed,
            double defenderWeightKg,
            double defenderChinMult,
            double defenderMobilityScore,
            int isKickOrKnee
        );

        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern DfcSpringState dfc_step_spring_damper(
            DfcSpringState state,
            double target,
            double stiffness,
            double dampingRatio,
            double dtSec
        );

        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern DfcGrappleExchangeOutput dfc_solve_grapple_exchange(
            double atkWeightKg,
            int atkHeightCm,
            int atkWrestling,
            int atkGrappling,
            double atkGrappleForce,
            double defWeightKg,
            int defHeightCm,
            int defWrestling,
            double defMobilityScore,
            double defStaminaRatio
        );

        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern double dfc_compute_grapple_exertion_mult(
            double rest_pct,
            double cns_fatigue,
            double muscle_pct,
            double body_fat_pct,
            double weight_kg,
            double natural_weight_kg
        );

        [DllImport("dfc_physics", CallingConvention = CallingConvention.Cdecl)]
        public static extern DfcExtraEffortOutput dfc_evaluate_extra_effort(
            double player_power,
            double opponent_power,
            double player_stamina_ratio,
            int is_grappling
        );
    }
}
