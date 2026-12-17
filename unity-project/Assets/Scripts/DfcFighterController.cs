using System.Collections;
using UnityEngine;

namespace DfcUnity
{
    public enum DfcFaceStyle
    {
        ClassicAthletic,
        BroadHeavy,
        SharpLean,
        Veteran
    }

    /// <summary>
    /// DFC v6.0 Unity 6 Dövüşçü Kontrolcüsü:
    /// - Blender 5.3'ten aktarılan DfovzGjCRTP 7.9-kafa 4-bölgeli UV atlaslı tek parça dfc_fighter.fbx (79 klip) modelini yönetir
    /// - Gerçek SkinnedMeshRenderer BlendShape (Muscle / Fat / Lean + 4 İnsan Yüz Tipi) + GPU Dövme/Morarma/Kesik harmanlaması
    /// - C++20 dfc_physics.dll üzerinden Hareket Kabiliyeti, Güreş Efor Çarpanı, Ekstra Efor ve Yay-Sönümleyici Geri Tepme
    /// </summary>
    public class DfcFighterController : MonoBehaviour
    {
        [Header("Blender v6 FBX Rig & Animator (79 Clips @ 30 FPS)")]
        public Animator fighterAnimator;
        public SkinnedMeshRenderer[] morphRenderers;
        public Renderer bodySkinRenderer;
        public Texture2D activeTattooTexture;

        [Header("Fighter Face, Wounds & Anthropometrics")]
        public DfcFaceStyle faceStyle = DfcFaceStyle.ClassicAthletic;
        [Range(0f, 1f)] public float bruiseLevel = 0f;
        [Range(0f, 1f)] public float cutLevel = 0f;
        [Range(160, 208)] public int heightCm = 180;
        [Range(24f, 58f)] public float musclePct = 38f;
        [Range(6f, 32f)] public float bodyFatPct = 14f;
        [Range(20, 100)] public int cardioStat = 50;
        [Range(20, 100)] public int speedStat = 50;
        [Range(20, 100)] public int wrestlingStat = 55;
        [Range(20, 100)] public int grapplingStat = 55;

        private DfcBiomechanicsOutput _cachedBio;
        private DfcSpringState _recoilSpring;
        private Vector3 _baseLocalPosition;
        private MaterialPropertyBlock _mpb;

        private static readonly int PropTattooTex = Shader.PropertyToID("_TattooTex");
        private static readonly int PropHasTattoo = Shader.PropertyToID("_HasTattoo");
        private static readonly int PropMuscleWeight = Shader.PropertyToID("_MuscleWeight");
        private static readonly int PropFatWeight = Shader.PropertyToID("_FatWeight");
        private static readonly int PropLeanWeight = Shader.PropertyToID("_LeanWeight");
        private static readonly int PropBruiseLevel = Shader.PropertyToID("_BruiseLevel");
        private static readonly int PropCutLevel = Shader.PropertyToID("_CutLevel");

        private void Awake()
        {
            if (fighterAnimator == null)
                fighterAnimator = GetComponentInChildren<Animator>();
            if (morphRenderers == null || morphRenderers.Length == 0)
                morphRenderers = GetComponentsInChildren<SkinnedMeshRenderer>(true);
            _baseLocalPosition = transform.localPosition;
            _mpb = new MaterialPropertyBlock();
        }

        private void Start()
        {
            ApplyBodyMorphsAndNativePhysics();
        }

        private void Update()
        {
            if (System.Math.Abs(_recoilSpring.position) > 0.0005 || System.Math.Abs(_recoilSpring.velocity) > 0.0005)
            {
                _recoilSpring = DfcNativePhysicsBridge.dfc_step_spring_damper(_recoilSpring, 0.0, 95.0, 0.78, Time.deltaTime);
                Vector3 backOffset = -transform.forward * (float)_recoilSpring.position;
                transform.localPosition = _baseLocalPosition + backOffset;
            }
        }

        public void ApplyBodyMorphsAndNativePhysics()
        {
            double meters = heightCm / 100.0;
            double naturalKg = 23.35 * meters * meters;
            double weightKg = naturalKg
                + (musclePct - 38.0) * (naturalKg * 0.0135)
                + (bodyFatPct - 14.0) * (naturalKg * 0.0115);

            var inp = new DfcFighterInput
            {
                height_cm = heightCm,
                natural_weight_kg = naturalKg,
                weight_kg = weightKg,
                muscle_pct = musclePct,
                body_fat_pct = bodyFatPct,
                rest_pct = 100.0,
                cns_fatigue = 5.0,
                cardio_stat = cardioStat,
                speed_stat = speedStat
            };

            _cachedBio = DfcNativePhysicsBridge.dfc_evaluate_biomechanics(ref inp);

            float hScale = heightCm / 180f;
            transform.localScale = new Vector3(hScale, hScale, hScale);

            float muscleNorm = Mathf.Clamp01((musclePct - 35f) / 18f);
            float fatNorm = Mathf.Clamp01((bodyFatPct - 14.5f) / 14f);
            float rawLean = Mathf.Clamp01((13.5f - bodyFatPct) / 7f);
            float leanNorm = rawLean * (1f - muscleNorm * 0.45f);

            if (morphRenderers != null)
            {
                foreach (var smr in morphRenderers)
                {
                    if (smr == null || smr.sharedMesh == null) continue;
                    int idxM = smr.sharedMesh.GetBlendShapeIndex("Muscle");
                    int idxF = smr.sharedMesh.GetBlendShapeIndex("Fat");
                    int idxL = smr.sharedMesh.GetBlendShapeIndex("Lean");
                    if (idxM >= 0) smr.SetBlendShapeWeight(idxM, muscleNorm * 100f);
                    if (idxF >= 0) smr.SetBlendShapeWeight(idxF, fatNorm * 100f);
                    if (idxL >= 0) smr.SetBlendShapeWeight(idxL, leanNorm * 100f);

                    int idxBroad = smr.sharedMesh.GetBlendShapeIndex("Face_BroadHeavy");
                    int idxSharp = smr.sharedMesh.GetBlendShapeIndex("Face_SharpLean");
                    int idxVet = smr.sharedMesh.GetBlendShapeIndex("Face_Veteran");
                    if (idxBroad >= 0) smr.SetBlendShapeWeight(idxBroad, faceStyle == DfcFaceStyle.BroadHeavy ? 100f : 0f);
                    if (idxSharp >= 0) smr.SetBlendShapeWeight(idxSharp, faceStyle == DfcFaceStyle.SharpLean ? 100f : 0f);
                    if (idxVet >= 0) smr.SetBlendShapeWeight(idxVet, faceStyle == DfcFaceStyle.Veteran ? 100f : 0f);
                }
            }

            // Sync GPU Tattoo & Anatomical Muscle/Fat/Lean Contour + Bruise/Cut Trauma (Zero GC via MaterialPropertyBlock!)
            if (bodySkinRenderer != null)
            {
                bodySkinRenderer.GetPropertyBlock(_mpb);
                if (activeTattooTexture != null)
                {
                    _mpb.SetTexture(PropTattooTex, activeTattooTexture);
                    _mpb.SetFloat(PropHasTattoo, 1.0f);
                }
                else
                {
                    _mpb.SetFloat(PropHasTattoo, 0.0f);
                }
                _mpb.SetFloat(PropMuscleWeight, muscleNorm);
                _mpb.SetFloat(PropFatWeight, fatNorm);
                _mpb.SetFloat(PropLeanWeight, leanNorm);
                _mpb.SetFloat(PropBruiseLevel, bruiseLevel);
                _mpb.SetFloat(PropCutLevel, cutLevel);
                bodySkinRenderer.SetPropertyBlock(_mpb);
            }

            if (fighterAnimator != null)
            {
                fighterAnimator.speed = (float)_cachedBio.anim_speed_mult;
            }
        }

        public DfcStrikeImpulseOutput ReceiveNativeStrikeImpulse(
            double baseDamage,
            double attackerWeightKg,
            double attackerPowerMult,
            double attackerAnimSpeed,
            bool isKickOrKnee)
        {
            double meters = heightCm / 100.0;
            double defWeightKg = 23.35 * meters * meters + (musclePct - 38.0) * 0.9 + (bodyFatPct - 14.0) * 0.8;
            var impulse = DfcNativePhysicsBridge.dfc_solve_strike_impulse(
                baseDamage,
                attackerWeightKg,
                attackerPowerMult,
                attackerAnimSpeed,
                defWeightKg,
                _cachedBio.chin_durability_mult > 0 ? _cachedBio.chin_durability_mult : 1.0,
                _cachedBio.mobility_score > 0 ? _cachedBio.mobility_score : 70.0,
                isKickOrKnee ? 1 : 0
            );
            _baseLocalPosition = transform.localPosition;
            _recoilSpring.velocity += impulse.knockback_meters * 7.5;
            StartCoroutine(HitstopFreezeRoutine(impulse.hitstop_frames));
            return impulse;
        }

        public DfcGrappleExchangeOutput EvaluateNativeGrappleVs(DfcFighterController defender, double defenderStaminaRatio = 0.8)
        {
            if (defender == null) return default;
            double atkW = 23.35 * (heightCm / 100.0) * (heightCm / 100.0);
            double defW = 23.35 * (defender.heightCm / 100.0) * (defender.heightCm / 100.0);
            return DfcNativePhysicsBridge.dfc_solve_grapple_exchange(
                atkW, heightCm, wrestlingStat, grapplingStat,
                _cachedBio.grapple_force_mult > 0 ? _cachedBio.grapple_force_mult : 1.0,
                defW, defender.heightCm, defender.wrestlingStat,
                defender._cachedBio.mobility_score > 0 ? defender._cachedBio.mobility_score : 70.0,
                defenderStaminaRatio
            );
        }

        public void PlayMmaClipWithHitstop(string clipName, bool isHeavyImpact)
        {
            if (fighterAnimator != null)
            {
                fighterAnimator.CrossFadeInFixedTime(clipName, 0.06f);
            }
            if (isHeavyImpact)
            {
                StartCoroutine(HitstopFreezeRoutine(_cachedBio.hitstop_frames));
            }
        }

        /// <summary>
        /// Synchronizes two fighters at exact pairDistance facing each other to play
        /// Blender v4 paired grappling clips (ClinchKnee, DoubleLeg, BodyLockSlam, GroundPound, Armbar, GuillotineChoke).
        /// </summary>
        public void PlayPairedGrapple(
            DfcFighterController defender,
            string atkClip,
            string defClip,
            float pairDistance,
            float impactDelaySec = 0.45f)
        {
            if (defender == null) return;
            Vector3 midpoint = (transform.position + defender.transform.position) * 0.5f;
            midpoint.y = 0f;
            Vector3 dir = defender.transform.position - transform.position;
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.001f) dir = Vector3.right;
            dir.Normalize();

            transform.position = midpoint - dir * (pairDistance * 0.5f);
            defender.transform.position = midpoint + dir * (pairDistance * 0.5f);
            transform.rotation = Quaternion.LookRotation(dir, Vector3.up);
            defender.transform.rotation = Quaternion.LookRotation(-dir, Vector3.up);

            if (fighterAnimator != null)
            {
                fighterAnimator.speed = 1.0f;
                fighterAnimator.CrossFadeInFixedTime(atkClip, 0.06f);
            }
            if (defender.fighterAnimator != null)
            {
                defender.fighterAnimator.speed = 1.0f;
                defender.fighterAnimator.CrossFadeInFixedTime(defClip, 0.06f);
            }

            StartCoroutine(DelayedPairedHitstopRoutine(defender, impactDelaySec, Mathf.Max(3, _cachedBio.hitstop_frames)));
        }

        private IEnumerator DelayedPairedHitstopRoutine(DfcFighterController defender, float delaySec, int frames)
        {
            yield return new WaitForSeconds(delaySec);
            StartCoroutine(HitstopFreezeRoutine(frames));
            if (defender != null)
                defender.StartCoroutine(defender.HitstopFreezeRoutine(frames));
        }

        private IEnumerator HitstopFreezeRoutine(int frames)
        {
            if (fighterAnimator == null) yield break;
            float prevSpeed = fighterAnimator.speed;
            fighterAnimator.speed = 0.02f;
            for (int i = 0; i < Mathf.Max(2, frames); i++)
            {
                yield return null;
            }
            fighterAnimator.speed = prevSpeed;
        }
    }
}
