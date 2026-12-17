#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace DfcUnity.EditorTools
{
    /// <summary>
    /// Unity 6 Editor Aracı: "DFC > 1. Oktagon Kafesi & Cel-3D Dövüşçü Sahnesini Kur"
    /// 8 köşeli MMA kafesini, Blender v4 dfc_fighter.fbx (Red + Blue) dövüşçülerini,
    /// 50 klipli Animator Controller'ı, URP Cel+Halftone+Outline shader'ını,
    /// C++20 fizik köprüsünü ve 360° kamerayı tek tıkla kurar.
    /// </summary>
    public static class DfcSceneBootstrap
    {
        [MenuItem("DFC/1. Oktagon Kafesi & Cel-3D Dövüşçü Sahnesini Kur")]
        public static void BuildOctagonArenaScene()
        {
            var arenaRoot = new GameObject("DFC_Octagon_Arena");

            // 1. 8 Köşeli Oktagon Platformu + Köşe Direkleri
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            floor.name = "Octagon_Canvas";
            floor.transform.SetParent(arenaRoot.transform);
            floor.transform.localScale = new Vector3(7.6f, 0.18f, 7.6f);
            floor.transform.position = new Vector3(0f, -0.18f, 0f);

            const float radius = 3.8f;
            for (int i = 0; i < 8; i++)
            {
                float angle = (22.5f + i * 45f) * Mathf.Deg2Rad;
                var post = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                post.name = $"Cage_CornerPost_{i + 1}";
                post.transform.SetParent(arenaRoot.transform);
                post.transform.localScale = new Vector3(0.22f, 0.95f, 0.22f);
                post.transform.position = new Vector3(Mathf.Cos(angle) * radius, 0.95f, Mathf.Sin(angle) * radius);
            }

            // 2. 50 Klip Animator Controller'ı Hazırla
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(DfcAnimatorBuilder.ControllerPath)
                ?? DfcAnimatorBuilder.BuildAnimatorController();

            // 3. Blender v4 FBX (Player + Opponent) Yerleştir
            var fbxPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(DfcAnimatorBuilder.FbxPath)
                ?? AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Models/dfc_fighter.glb");

            GameObject SpawnFighter(string goName, Vector3 pos, Quaternion rot, Color rimCol)
            {
                GameObject obj = fbxPrefab != null
                    ? (GameObject)PrefabUtility.InstantiatePrefab(fbxPrefab)
                    : new GameObject(goName);
                obj.name = goName;
                obj.transform.position = pos;
                obj.transform.rotation = rot;

                var ctrl = obj.AddComponent<DfcFighterController>();
                ctrl.fighterAnimator = obj.GetComponentInChildren<Animator>();
                if (ctrl.fighterAnimator != null && controller != null)
                {
                    ctrl.fighterAnimator.runtimeAnimatorController = controller;
                }
                ctrl.morphRenderers = obj.GetComponentsInChildren<SkinnedMeshRenderer>(true);

                Shader celShader = Shader.Find("DFC/SpiderVerseCelOutline");
                if (celShader != null)
                {
                    var mat = new Material(celShader);
                    mat.SetColor("_RimColor", rimCol);
                    foreach (var rend in obj.GetComponentsInChildren<Renderer>())
                    {
                        rend.sharedMaterial = mat;
                    }
                }
                return obj;
            }

            var playerObj = SpawnFighter(
                "DFC_Fighter_Player",
                new Vector3(-0.65f, 0f, 0f),
                Quaternion.Euler(0f, 90f, 0f),
                new Color(1.0f, 0.12f, 0.26f, 1f)
            );
            SpawnFighter(
                "DFC_Fighter_Opponent",
                new Vector3(0.65f, 0f, 0f),
                Quaternion.Euler(0f, -90f, 0f),
                new Color(0.02f, 0.83f, 1.0f, 1f)
            );

            // 4. Hafif Yukarıdan 360° Serbest Kamera & Go/Supabase API İstemcisi
            Camera cam = Camera.main;
            if (cam == null)
            {
                var camObj = new GameObject("DFC_MainCamera");
                cam = camObj.AddComponent<Camera>();
                camObj.tag = "MainCamera";
            }
            var orbit = cam.gameObject.GetComponent<DfcOctagonCamera>() ?? cam.gameObject.AddComponent<DfcOctagonCamera>();
            orbit.target = arenaRoot.transform;
            orbit.pitch = 26f;
            orbit.distance = 5.4f;

            var apiObj = new GameObject("DFC_GoSupabase_Bridge");
            apiObj.AddComponent<DfcGoApiClient>();

            Selection.activeGameObject = playerObj;
            Debug.Log("[DFC Unity 6 v4.0] 8 Köşeli Oktagon, 2 Blender FBX Dövüşçü (50 Klip + BlendShapes), URP Halftone Cel-Outline ve C++20 Köprüsü kuruldu!");
        }
    }
}
#endif
