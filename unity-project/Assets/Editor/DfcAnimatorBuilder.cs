#if UNITY_EDITOR
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace DfcUnity.EditorTools
{
    /// <summary>
    /// Unity 6 Editor Aracı: Assets/Models/dfc_fighter.fbx içindeki 79 Blender v6.0 (30 FPS) MMA,
    /// Kombo ve İkili Güreş klibini tarayıp Assets/Animations/DFC_FighterAnimator.controller üretir.
    /// Hem Editor menüsünden hem -batchmode -executeMethod ile çalışır.
    /// </summary>
    public static class DfcAnimatorBuilder
    {
        public const string FbxPath = "Assets/Models/dfc_fighter.fbx";
        public const string ControllerDir = "Assets/Animations";
        public const string ControllerPath = "Assets/Animations/DFC_FighterAnimator.controller";

        [MenuItem("DFC/2. 79 Klip Animator Controller Oluştur (v6 FBX)")]
        public static AnimatorController BuildAnimatorController()
        {
            if (!Directory.Exists(ControllerDir))
            {
                Directory.CreateDirectory(ControllerDir);
            }

            // Ensure FBX clips are imported cleanly with Generic/BlendShapes enabled
            var importer = AssetImporter.GetAtPath(FbxPath) as ModelImporter;
            if (importer != null)
            {
                importer.importBlendShapes = true;
                importer.importAnimation = true;
                importer.animationType = ModelImporterAnimationType.Generic;
                importer.SaveAndReimport();
            }

            var allAssets = AssetDatabase.LoadAllAssetsAtPath(FbxPath);
            var clips = allAssets
                .OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview__"))
                .OrderBy(c => c.name)
                .ToArray();

            var controller = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
            var rootSm = controller.layers[0].stateMachine;

            AnimatorState idleState = null;
            foreach (var clip in clips)
            {
                // Strip any "Armature|" prefix if Unity FBX importer prepended it
                string cleanName = clip.name.Contains("|")
                    ? clip.name.Substring(clip.name.LastIndexOf('|') + 1)
                    : clip.name;
                var st = rootSm.AddState(cleanName);
                st.motion = clip;
                if (cleanName == "IdleGuard")
                {
                    idleState = st;
                }
            }

            if (idleState != null)
            {
                rootSm.defaultState = idleState;
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[DFC Unity 6] DFC_FighterAnimator.controller {clips.Length} MMA/Güreş klibi ile oluşturuldu!");
            return controller;
        }
    }
}
#endif
