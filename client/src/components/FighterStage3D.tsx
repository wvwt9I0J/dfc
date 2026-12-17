// ============================================================================
// DFC v5.0 — BLENDER 5.3 SINGLE-PIECE GLB + GPU TATTOO/ANATOMY SHADER + 67 CLIPS
// ============================================================================
// - Loads ./models/dfc_fighter.glb (4-zone anatomical UV atlas, 67 IK-baked clips @ 30fps,
//   GPU Morph Targets: Muscle / Fat / Lean, 9 hairstyles, 5 upper outfits, beard, headband,
//   nose bandage, 7 vivid Photoshop tattoos, 8 fight-shorts designs).
// - Renders tattoos & Muscle/Fat/Lean body contour lines directly on GPU (flipY=false!).
// - Includes ULTRA GPU / AKICI 60FPS performance mode + ARKA / DÖVME back-inspect camera.
// ============================================================================
import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/examples/jsm/utils/SkeletonUtils.js';
import type { FighterCosmetics, FightPose } from '../types/game';
import {
  buildMmaOctagonCage,
  type ArenaThemeId,
  type LeagueArenaTier,
  type OctagonArenaHandle,
} from './three/octagonArenaBuilder';
import {
  createComicAssetTexture,
  createComicCelMaterial,
  createFighterBodyCelMaterial,
  createFighterHeadComicMaterial,
  createShortsPatternTexture,
  createSkinnedInkOutlineMaterial,
  createSteppedCelGradient,
  type BodyAnatomyUniformHandle,
} from './three/celComicMaterial';
import {
  applyMorphWeightsToMeshes,
  computeMorphWeights,
  DfcFightDirector,
  playActorClip,
  type ComicImpactPopup,
  type DirectedFighterActor,
} from './three/fightDirector';

export interface StageFighterVisual {
  heightCm: number;
  musclePct: number;
  bodyFatPct: number;
  stance: 'orthodox' | 'southpaw';
  cosmetics: FighterCosmetics;
  pose: FightPose;
  isGrounded?: boolean;
  animSpeedMult?: number;
  xPos?: number;
  facing: 1 | -1;
  bruiseLevel?: number;
  cutLevel?: number;
  staminaRatio?: number;
}

type CameraPresetId =
  | 'elevated_tv'
  | 'top_octagon'
  | 'cage_closeup'
  | 'corner_angle'
  | 'back_tattoo';
type ShowcasePreviewClip =
  | 'IdleGuard'
  | 'Combo_JabCrossHook'
  | 'SupermanPunch'
  | 'HighKick'
  | 'WalkoutIntro';

interface FighterStage3DProps {
  mode: 'showcase' | 'arena';
  arenaTheme?: ArenaThemeId;
  leagueTier?: LeagueArenaTier;
  primaryFighter: StageFighterVisual;
  opponentFighter?: StageFighterVisual;
  exchangeSeq?: number;
  impactFlash?: boolean;
  heightPx?: number;
}

let cachedGltfPromise: Promise<GLTF> | null = null;
function loadDfcFighterGltf(): Promise<GLTF> {
  if (!cachedGltfPromise) {
    const loader = new GLTFLoader();
    cachedGltfPromise = new Promise<GLTF>((resolve, reject) => {
      loader.load('./models/dfc_fighter.glb', resolve, undefined, reject);
    });
  }
  return cachedGltfPromise;
}

interface FighterSceneRig {
  actor: DirectedFighterActor;
  modelRoot: THREE.Object3D;
  anatomyUniforms: BodyAnatomyUniformHandle;
  ownedTextures: THREE.Texture[];
  ownedMaterials: THREE.Material[];
  ownedGeometries: THREE.BufferGeometry[];
}

function disposeRig(scene: THREE.Scene, rig: FighterSceneRig | null): void {
  if (!rig) return;
  scene.remove(rig.actor.wrapper);
  rig.actor.mixer.stopAllAction();
  rig.ownedTextures.forEach((t) => t.dispose());
  rig.ownedMaterials.forEach((m) => m.dispose());
  rig.ownedGeometries.forEach((g) => g.dispose());
}

function buildStylizedBlenderActor(
  gltf: GLTF,
  v: StageFighterVisual,
  _isShowcase: boolean,
  celGradient: THREE.DataTexture,
  rimHex: number
): FighterSceneRig {
  const wrapper = new THREE.Group();
  const cloned = SkeletonUtils.clone(gltf.scene);
  wrapper.add(cloned);

  // Soft ink ground contact shadow disc (always fast even in 60FPS perf mode!)
  const shadowGeo = new THREE.CircleGeometry(0.50, 28);
  const shadowMat = new THREE.MeshBasicMaterial({
    color: 0x04050a,
    transparent: true,
    opacity: 0.56,
    depthWrite: false,
  });
  const shadowDisc = new THREE.Mesh(shadowGeo, shadowMat);
  shadowDisc.rotation.x = -Math.PI / 2;
  shadowDisc.position.y = 0.008;
  wrapper.add(shadowDisc);

  const ownedTextures: THREE.Texture[] = [];
  const ownedMaterials: THREE.Material[] = [shadowMat];
  const ownedGeometries: THREE.BufferGeometry[] = [shadowGeo];

  const hScale = v.heightCm / 180;
  cloned.scale.set(hScale, hScale, hScale);

  const initMorph = computeMorphWeights(v.musclePct, v.bodyFatPct);
  const { material: matSkin, anatomyUniforms } = createFighterBodyCelMaterial({
    cosmetics: v.cosmetics,
    gradientMap: celGradient,
    rimColor: rimHex,
    initialMuscleWeight: initMorph.Muscle,
    initialFatWeight: initMorph.Fat,
    initialLeanWeight: initMorph.Lean,
    ownedTextures,
  });
  const matHeadSkin = createFighterHeadComicMaterial({
    skinTone: v.cosmetics.skinTone,
    gradientMap: celGradient,
    rimColor: rimHex,
    anatomyUniforms,
    ownedTextures,
  });

  const shortsTex = createShortsPatternTexture(v.cosmetics);
  if (shortsTex) ownedTextures.push(shortsTex);
  let matWrapRef: THREE.MeshToonMaterial | null = null;
  let matHoodieRef: THREE.MeshToonMaterial | null = null;
  const handwrapTex = createComicAssetTexture('./textures/comic/handwrap_comic.png', ownedTextures, (loaded) => {
    if (matWrapRef) {
      matWrapRef.map = loaded;
      matWrapRef.needsUpdate = true;
    }
  });
  const hoodieTex = createComicAssetTexture('./textures/comic/brok_hoodie_comic.png', ownedTextures, (loaded) => {
    if (matHoodieRef) {
      matHoodieRef.map = loaded;
      matHoodieRef.color.set('#ffffff');
      matHoodieRef.needsUpdate = true;
    }
  });

  const accentHex = v.cosmetics.shortsAccentColor || '#e11d48';
  const primaryHex = v.cosmetics.shortsPrimaryColor || '#09090b';

  const matShortsPrimary = createComicCelMaterial({
    color: '#ffffff',
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.38,
    hatchStrength: 0.28,
    map: shortsTex,
    doubleSided: true,
  });
  const matShortsAccent = createComicCelMaterial({
    color: accentHex,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.55,
    hatchStrength: 0.22,
    doubleSided: true,
  });
  const matGloveBase = createComicCelMaterial({
    color: '#14161e',
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.35,
    hatchStrength: 0.20,
  });
  const matGloveAccent = createComicCelMaterial({
    color: v.cosmetics.gloveColor,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.62,
    hatchStrength: 0.18,
  });
  const matWrap = createComicCelMaterial({
    color: '#ffffff',
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.34,
    hatchStrength: 0.22,
    map: handwrapTex,
  });
  matWrapRef = matWrap;
  const matHeadband = createComicCelMaterial({
    color: accentHex,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.58,
    hatchStrength: 0.20,
    doubleSided: true,
  });
  const matHair = createComicCelMaterial({
    color: v.cosmetics.hairColor,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.45,
    hatchStrength: 0.18,
  });
  const matHoodie = createComicCelMaterial({
    color: '#1e2028',
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.52,
    hatchStrength: 0.26,
    map: hoodieTex,
    doubleSided: true,
  });
  matHoodieRef = matHoodie;
  const matHoodieTrim = createComicCelMaterial({
    color: accentHex,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.68,
    hatchStrength: 0.12,
    doubleSided: true,
  });
  const matRashguard = createComicCelMaterial({
    color: primaryHex === '#09090b' ? '#131b2e' : primaryHex,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.50,
    hatchStrength: 0.26,
    doubleSided: true,
  });
  const matRashguardTrim = createComicCelMaterial({
    color: accentHex,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.65,
    hatchStrength: 0.14,
    doubleSided: true,
  });
  const matMuayGear = createComicCelMaterial({
    color: accentHex,
    gradientMap: celGradient,
    rimColor: 0xf59e0b,
    rimStrength: 0.65,
    hatchStrength: 0.18,
  });
  const matSamboJacket = createComicCelMaterial({
    color: primaryHex === '#09090b' ? '#b91c1c' : primaryHex,
    gradientMap: celGradient,
    rimColor: rimHex,
    rimStrength: 0.44,
    hatchStrength: 0.30,
    doubleSided: true,
  });
  const matSamboBelt = createComicCelMaterial({
    color: '#101218',
    gradientMap: celGradient,
    rimColor: 0xfacc15,
    rimStrength: 0.50,
    hatchStrength: 0.20,
  });
  const matEyeWhite = new THREE.MeshBasicMaterial({ color: 0xf8fafc });
  const matEyePupil = new THREE.MeshBasicMaterial({ color: 0x07080d });
  const matBrow = new THREE.MeshBasicMaterial({ color: 0x0b0c12 });

  const matOutlineBody = createSkinnedInkOutlineMaterial(0.0082, 0x05060a);
  const matOutlineGear = createSkinnedInkOutlineMaterial(0.0062, 0x05060a);

  ownedMaterials.push(
    matSkin,
    matHeadSkin,
    matShortsPrimary,
    matShortsAccent,
    matGloveBase,
    matGloveAccent,
    matWrap,
    matHeadband,
    matHair,
    matHoodie,
    matHoodieTrim,
    matRashguard,
    matRashguardTrim,
    matMuayGear,
    matSamboJacket,
    matSamboBelt,
    matEyeWhite,
    matEyePupil,
    matBrow,
    matOutlineBody,
    matOutlineGear
  );

  const byOrigMatName: Record<string, THREE.Material> = {
    Mat_Skin: matSkin,
    Mat_HeadSkin: matHeadSkin,
    Mat_ShortsPrimary: matShortsPrimary,
    Mat_ShortsAccent: matShortsAccent,
    Mat_Glove: matGloveBase,
    Mat_GloveAccent: matGloveAccent,
    Mat_Wrap: matWrap,
    Mat_Headband: matHeadband,
    Mat_Hair: matHair,
    Mat_Hoodie: matHoodie,
    Mat_HoodieTrim: matHoodieTrim,
    Mat_Rashguard: matRashguard,
    Mat_RashguardTrim: matRashguardTrim,
    Mat_MuayGear: matMuayGear,
    Mat_SamboJacket: matSamboJacket,
    Mat_SamboBelt: matSamboBelt,
    Mat_Eye: matEyeWhite,
    Mat_Pupil: matEyePupil,
    Mat_Brow: matBrow,
  };

  // Backwards-compatible v5 cosmetic defaults for existing saved careers!
  const activeOutfit =
    v.cosmetics.outfitStyle ?? (v.cosmetics.walkoutHoodie ? 'street_hoodie' : 'shirtless');
  const activeHeadAcc = v.cosmetics.headAccessory ?? 'both';

  const outlinePairs: Array<{ mesh: THREE.SkinnedMesh; mat: THREE.Material }> = [];
  const morphMeshes: THREE.SkinnedMesh[] = [];

  cloned.traverse((node) => {
    if (!(node instanceof THREE.Mesh)) return;
    const n = node.name;
    const parentName = node.parent?.name ?? '';
    const fullTag = `${parentName} ${n}`;

    // 1. 11 Hairstyles Visibility
    if (fullTag.includes('Hair_buzz')) {
      node.visible = v.cosmetics.hairStyle === 'buzz';
    } else if (fullTag.includes('Hair_spiky')) {
      node.visible = v.cosmetics.hairStyle === 'spiky';
    } else if (fullTag.includes('Hair_mullet')) {
      node.visible = v.cosmetics.hairStyle === 'mullet';
    } else if (fullTag.includes('Hair_braids')) {
      node.visible = v.cosmetics.hairStyle === 'braids';
    } else if (fullTag.includes('Hair_topknot')) {
      node.visible = v.cosmetics.hairStyle === 'topknot';
    } else if (fullTag.includes('Hair_mohawk')) {
      node.visible = v.cosmetics.hairStyle === 'mohawk';
    } else if (fullTag.includes('Hair_dreads')) {
      node.visible = v.cosmetics.hairStyle === 'dreads';
    } else if (fullTag.includes('Hair_afro_fade')) {
      node.visible = v.cosmetics.hairStyle === 'afro_fade';
    } else if (fullTag.includes('Hair_undercut_slick')) {
      node.visible = v.cosmetics.hairStyle === 'undercut_slick';
    } else if (fullTag.includes('Hair_curly_crop')) {
      node.visible = v.cosmetics.hairStyle === 'curly_crop';
    }
    // 2. 5 Upper Outfits Visibility
    else if (fullTag.includes('Mesh_Hoodie') || fullTag.includes('DFC_Hoodie')) {
      node.visible = activeOutfit === 'street_hoodie';
    } else if (fullTag.includes('Mesh_Rashguard') || fullTag.includes('DFC_Rashguard')) {
      node.visible = activeOutfit === 'rashguard';
    } else if (fullTag.includes('Mesh_MuayGear') || fullTag.includes('DFC_MuayGear')) {
      node.visible = activeOutfit === 'muay_mongkhon';
    } else if (fullTag.includes('Mesh_SamboJacket') || fullTag.includes('DFC_SamboJacket')) {
      node.visible = activeOutfit === 'sambo_kurtka';
    }
    // 3. Head & Face Accessories (Headband, Nose Bandage, Beard, Goatee)
    else if (fullTag.includes('Mesh_Headband')) {
      node.visible =
        activeHeadAcc === 'both' ||
        activeHeadAcc === 'red_headband' ||
        activeHeadAcc === 'beard_headband' ||
        activeHeadAcc === 'goatee_headband';
    } else if (fullTag.includes('Mesh_NoseBandage')) {
      node.visible = activeHeadAcc === 'both' || activeHeadAcc === 'nose_bandage';
    } else if (fullTag.includes('Mesh_Beard')) {
      node.visible = activeHeadAcc === 'beard_only' || activeHeadAcc === 'beard_headband';
    } else if (fullTag.includes('Mesh_Goatee')) {
      node.visible = activeHeadAcc === 'goatee_only' || activeHeadAcc === 'goatee_headband';
    }

    const mapOne = (m: THREE.Material) => byOrigMatName[m.name] ?? m;
    if (Array.isArray(node.material)) {
      node.material = node.material.map(mapOne);
    } else if (node.material) {
      node.material = mapOne(node.material);
    }

    node.castShadow = true;
    node.receiveShadow = true;

    if (node instanceof THREE.SkinnedMesh) {
      if (node.morphTargetDictionary && node.morphTargetInfluences) {
        morphMeshes.push(node);
      }
      const isSmallFacePart =
        fullTag.includes('Mesh_Eyes') ||
        fullTag.includes('Mesh_Brows') ||
        fullTag.includes('Mesh_NoseBandage') ||
        fullTag.includes('Mesh_Beard') ||
        fullTag.includes('Mesh_Goatee');
      if (node.visible && !isSmallFacePart) {
        const isBody = fullTag.includes('Mesh_Body') || fullTag.includes('DFC_Body');
        outlinePairs.push({
          mesh: node,
          mat: isBody ? matOutlineBody : matOutlineGear,
        });
      }
    }
  });

  for (const { mesh: sm, mat } of outlinePairs) {
    const outMesh = new THREE.SkinnedMesh(sm.geometry, mat);
    outMesh.name = `${sm.name}_InkOutline`;
    outMesh.bind(sm.skeleton, sm.bindMatrix);
    if (sm.morphTargetDictionary && sm.morphTargetInfluences) {
      outMesh.morphTargetDictionary = sm.morphTargetDictionary;
      outMesh.morphTargetInfluences = sm.morphTargetInfluences;
    }
    outMesh.frustumCulled = false;
    sm.parent?.add(outMesh);
  }

  applyMorphWeightsToMeshes(morphMeshes, v.musclePct, v.bodyFatPct, v.cosmetics.faceStyle ?? 'classic_athletic');

  const mixer = new THREE.AnimationMixer(cloned);
  const actions = new Map<string, THREE.AnimationAction>();
  for (const clip of gltf.animations) {
    const act = mixer.clipAction(clip);
    actions.set(clip.name, act);
  }

  const actor: DirectedFighterActor = {
    wrapper,
    mixer,
    actions,
    morphMeshes,
    currentClip: '',
    clipElapsed: 0,
    clipDuration: 1.0,
    clipIsLoop: true,
    pendingImpactFired: true,
    pendingImpactTime: 0,
  };

  playActorClip(actor, 'IdleGuard', true, true, 0.0);

  return {
    actor,
    modelRoot: cloned,
    anatomyUniforms,
    ownedTextures,
    ownedMaterials,
    ownedGeometries,
  };
}

function buildComicCombatVfx(): {
  group: THREE.Group;
  smearOuter: THREE.Mesh;
  smearInner: THREE.Mesh;
  ring: THREE.Mesh;
  dustPuffs: THREE.Mesh[];
} {
  const group = new THREE.Group();
  group.visible = false;

  const smearOuter = new THREE.Mesh(
    new THREE.RingGeometry(0.28, 0.56, 20, 1, -Math.PI * 0.45, Math.PI * 0.95),
    new THREE.MeshBasicMaterial({
      color: 0x05060a,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.92,
      depthWrite: false,
    })
  );
  const smearInner = new THREE.Mesh(
    new THREE.RingGeometry(0.32, 0.50, 20, 1, -Math.PI * 0.40, Math.PI * 0.85),
    new THREE.MeshBasicMaterial({
      color: 0xffffff,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.96,
      depthWrite: false,
    })
  );
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.16, 0.26, 28),
    new THREE.MeshBasicMaterial({
      color: 0xe11d48,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.92,
      depthWrite: false,
    })
  );

  const dustPuffs: THREE.Mesh[] = [];
  const puffGeo = new THREE.IcosahedronGeometry(0.11, 1);
  for (let i = 0; i < 6; i++) {
    const puff = new THREE.Mesh(
      puffGeo,
      new THREE.MeshBasicMaterial({
        color: i % 2 === 0 ? 0xf8fafc : 0xe2e8f0,
        transparent: true,
        opacity: 0.8,
        depthWrite: false,
      })
    );
    dustPuffs.push(puff);
    group.add(puff);
  }

  group.add(smearOuter, smearInner, ring);
  return { group, smearOuter, smearInner, ring, dustPuffs };
}

export const FighterStage3D: React.FC<FighterStage3DProps> = ({
  mode,
  arenaTheme = 'pro_spotlight_cage',
  leagueTier,
  primaryFighter,
  opponentFighter,
  exchangeSeq = 0,
  impactFlash = false,
  heightPx = 380,
}) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const celGradientRef = useRef<THREE.DataTexture | null>(null);
  const arenaHandleRef = useRef<OctagonArenaHandle | null>(null);
  const pRigRef = useRef<FighterSceneRig | null>(null);
  const oRigRef = useRef<FighterSceneRig | null>(null);
  const lastShowcaseClipRef = useRef<string>('');
  const showcaseClipRef = useRef<ShowcasePreviewClip>('IdleGuard');
  const spiderVerseSteppedRef = useRef<boolean>(false);

  const [activePreset, setActivePreset] = useState<CameraPresetId>('elevated_tv');
  const [showcaseClip, setShowcaseClip] = useState<ShowcasePreviewClip>('IdleGuard');
  const [spiderVerseStepped, setSpiderVerseStepped] = useState<boolean>(false);
  const [ultraGpuMode, setUltraGpuMode] = useState<boolean>(true);
  const [modelLoaded, setModelLoaded] = useState<boolean>(false);
  const [clipCount, setClipCount] = useState<number>(80);
  const [impactPopup, setImpactPopup] = useState<ComicImpactPopup | null>(null);

  const primaryRef = useRef<StageFighterVisual>(primaryFighter);
  const opponentRef = useRef<StageFighterVisual | undefined>(opponentFighter);
  const exchangeSeqRef = useRef<number>(exchangeSeq);
  primaryRef.current = primaryFighter;
  opponentRef.current = opponentFighter;
  exchangeSeqRef.current = exchangeSeq;
  showcaseClipRef.current = showcaseClip;
  spiderVerseSteppedRef.current = spiderVerseStepped;

  // Live toggle ULTRA GPU vs AKICI 60FPS without rebuilding WebGL context!
  useEffect(() => {
    const r = rendererRef.current;
    if (!r) return;
    r.setPixelRatio(ultraGpuMode ? Math.min(window.devicePixelRatio || 1, 2) : 1);
    r.shadowMap.enabled = ultraGpuMode;
  }, [ultraGpuMode]);

  const actorCosmeticKey = JSON.stringify({
    pc: primaryFighter.cosmetics,
    oc: opponentFighter ? opponentFighter.cosmetics : null,
  });

  const applyCameraPreset = (preset: CameraPresetId) => {
    setActivePreset(preset);
    const cam = cameraRef.current;
    const ctrl = controlsRef.current;
    if (!cam || !ctrl) return;

    if (mode === 'showcase') {
      if (preset === 'top_octagon') {
        cam.position.set(0, 4.6, 2.2);
        ctrl.target.set(0, 0.92, 0);
      } else if (preset === 'cage_closeup') {
        cam.position.set(0.28, 1.48, 2.02);
        ctrl.target.set(0, 1.24, 0);
      } else if (preset === 'back_tattoo') {
        cam.position.set(-0.35, 1.56, -2.28);
        ctrl.target.set(0, 1.18, 0);
      } else if (preset === 'corner_angle') {
        cam.position.set(-2.35, 1.95, 2.35);
        ctrl.target.set(0, 1.0, 0);
      } else {
        cam.position.set(0.68, 2.02, 3.20);
        ctrl.target.set(0, 1.02, 0);
      }
    } else {
      if (preset === 'top_octagon') {
        cam.position.set(0, 5.8, 2.2);
        ctrl.target.set(0, 0.72, 0);
      } else if (preset === 'cage_closeup') {
        cam.position.set(0, 1.52, 2.95);
        ctrl.target.set(0, 0.96, 0);
      } else if (preset === 'back_tattoo') {
        cam.position.set(0, 2.35, -4.2);
        ctrl.target.set(0, 0.95, 0);
      } else if (preset === 'corner_angle') {
        cam.position.set(-3.0, 2.35, 3.0);
        ctrl.target.set(0, 0.92, 0);
      } else {
        cam.position.set(0, 2.65, 4.55);
        ctrl.target.set(0, 0.92, 0);
      }
    }
    ctrl.update();
  };

  // 1. CORE WEBGL RENDERER & LOOP (Created ONCE per mount — ZERO context leak on cosmetic swaps!)
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    let disposed = false;
    let popupTimeout: number | null = null;
    const width = container.clientWidth || 640;
    const height = heightPx;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x07090f);
    scene.fog = new THREE.Fog(0x07090f, 15, 36);
    sceneRef.current = scene;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    } catch {
      return;
    }
    rendererRef.current = renderer;
    renderer.setSize(width, height);
    renderer.setPixelRatio(ultraGpuMode ? Math.min(window.devicePixelRatio || 1, 2) : 1);
    renderer.shadowMap.enabled = ultraGpuMode;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;

    container.replaceChildren(renderer.domElement);

    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 65);
    cameraRef.current = camera;

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.enablePan = true;
    controls.minDistance = 1.45;
    controls.maxDistance = 14.5;
    controls.maxPolarAngle = Math.PI * 0.49;
    controls.minPolarAngle = 0.14;
    controlsRef.current = controls;

    if (mode === 'showcase') {
      camera.position.set(0.68, 2.02, 3.20);
      controls.target.set(0, 1.02, 0);
    } else {
      camera.position.set(0, 2.65, 4.55);
      controls.target.set(0, 0.92, 0);
    }
    controls.update();

    const hemi = new THREE.HemisphereLight(0xf8fafc, 0x181928, 0.92);
    scene.add(hemi);

    const keyDir = new THREE.DirectionalLight(0xfff6e8, 2.4);
    keyDir.position.set(2.2, 5.5, 3.4);
    keyDir.castShadow = true;
    keyDir.shadow.mapSize.set(1024, 1024);
    scene.add(keyDir);

    const backFill = new THREE.DirectionalLight(0xe2e8f0, 0.85);
    backFill.position.set(-1.5, 3.6, -4.0);
    scene.add(backFill);

    const cyanRim = new THREE.DirectionalLight(0x06b6d4, 1.55);
    cyanRim.position.set(-4.0, 2.6, -2.8);
    scene.add(cyanRim);

    const crimsonRim = new THREE.DirectionalLight(0xe11d48, 1.45);
    crimsonRim.position.set(4.0, 2.6, -2.8);
    scene.add(crimsonRim);

    const celGradient = createSteppedCelGradient();
    celGradientRef.current = celGradient;
    const vfx = buildComicCombatVfx();
    scene.add(vfx.group);

    const director = new DfcFightDirector();
    director.onImpactPopup = (popup) => {
      if (disposed) return;
      setImpactPopup(popup);
      if (popupTimeout) window.clearTimeout(popupTimeout);
      popupTimeout = window.setTimeout(() => {
        if (!disposed) setImpactPopup(null);
      }, 520);
    };

    let frameId = 0;
    const clock = new THREE.Clock();

    const animate = () => {
      if (disposed) return;
      const rawDt = Math.min(0.05, clock.getDelta());
      const elapsedSec = clock.elapsedTime;
      const excitement = mode === 'arena' && director.vfxTimer > 0 ? 1.0 : mode === 'arena' ? 0.35 : 0.08;
      arenaHandleRef.current?.update(elapsedSec, excitement);

      const pRig = pRigRef.current;
      const oRig = oRigRef.current;

      if (pRig) {
        const pv = primaryRef.current;
        const hScale = pv.heightCm / 180;
        pRig.modelRoot.scale.set(hScale, hScale, hScale);
        applyMorphWeightsToMeshes(pRig.actor.morphMeshes, pv.musclePct, pv.bodyFatPct, pv.cosmetics.faceStyle ?? 'classic_athletic');

        // Live 60FPS GPU anatomical muscle/fat/lean + bruise/cut trauma uniform sync (0ms CPU cost!)
        const pw = computeMorphWeights(pv.musclePct, pv.bodyFatPct);
        pRig.anatomyUniforms.uMuscleWeight.value = pw.Muscle;
        pRig.anatomyUniforms.uFatWeight.value = pw.Fat;
        pRig.anatomyUniforms.uLeanWeight.value = pw.Lean;
        pRig.anatomyUniforms.uBruiseLevel.value = pv.bruiseLevel ?? 0.0;
        pRig.anatomyUniforms.uCutLevel.value = pv.cutLevel ?? 0.0;

        if (mode === 'showcase') {
          pRig.actor.wrapper.position.set(0, 0, 0);
          pRig.actor.wrapper.rotation.y = 0.22;
          const desired = showcaseClipRef.current;
          if (desired !== lastShowcaseClipRef.current) {
            lastShowcaseClipRef.current = desired;
            const isLoop = desired === 'IdleGuard';
            playActorClip(pRig.actor, desired, true, isLoop, 0.10);
          }
          pRig.actor.mixer.timeScale = pv.animSpeedMult ?? 1.0;
          pRig.actor.mixer.update(rawDt);
          pRig.actor.clipElapsed += rawDt * pRig.actor.mixer.timeScale;
          if (!pRig.actor.clipIsLoop && pRig.actor.clipElapsed >= pRig.actor.clipDuration - 0.04) {
            playActorClip(pRig.actor, 'IdleGuard', false, true, 0.14);
            showcaseClipRef.current = 'IdleGuard';
            lastShowcaseClipRef.current = 'IdleGuard';
            setShowcaseClip('IdleGuard');
          }
        } else if (oRig && opponentRef.current) {
          const ov = opponentRef.current;
          const oScale = ov.heightCm / 180;
          oRig.modelRoot.scale.set(oScale, oScale, oScale);
          applyMorphWeightsToMeshes(oRig.actor.morphMeshes, ov.musclePct, ov.bodyFatPct, ov.cosmetics.faceStyle ?? 'classic_athletic');

          const ow = computeMorphWeights(ov.musclePct, ov.bodyFatPct);
          oRig.anatomyUniforms.uMuscleWeight.value = ow.Muscle;
          oRig.anatomyUniforms.uFatWeight.value = ow.Fat;
          oRig.anatomyUniforms.uLeanWeight.value = ow.Lean;
          oRig.anatomyUniforms.uBruiseLevel.value = ov.bruiseLevel ?? 0.0;
          oRig.anatomyUniforms.uCutLevel.value = ov.cutLevel ?? 0.0;

          director.syncState(
            pRig.actor,
            oRig.actor,
            pv.pose,
            ov.pose,
            Boolean(pv.isGrounded),
            Boolean(ov.isGrounded),
            exchangeSeqRef.current,
            pv.staminaRatio ?? 1.0,
            ov.staminaRatio ?? 1.0
          );
          director.update(
            rawDt,
            pRig.actor,
            oRig.actor,
            pv.animSpeedMult ?? 1.0,
            ov.animSpeedMult ?? 1.0,
            spiderVerseSteppedRef.current
          );

          if (director.vfxTimer > 0) {
            const p = 1.0 - director.vfxTimer / 0.22;
            vfx.group.visible = true;
            vfx.group.position.copy(director.vfxPos);
            vfx.group.lookAt(camera.position);
            vfx.smearOuter.rotation.z = p * 2.2;
            vfx.smearInner.rotation.z = p * 2.2;
            const s = 0.75 + p * 0.95;
            vfx.smearOuter.scale.setScalar(s);
            vfx.smearInner.scale.setScalar(s);
            vfx.ring.scale.setScalar(0.5 + p * 2.4);
            (vfx.ring.material as THREE.MeshBasicMaterial).color.setHex(director.vfxColor);
            (vfx.ring.material as THREE.MeshBasicMaterial).opacity = Math.max(0, 1.0 - p);
            vfx.dustPuffs.forEach((puff, i) => {
              const ang = (i / vfx.dustPuffs.length) * Math.PI * 2 + p;
              const rad = 0.12 + p * 0.65;
              puff.position.set(Math.cos(ang) * rad, Math.sin(ang) * rad * 0.65, 0.05);
              puff.scale.setScalar(Math.max(0.01, (1.0 - p) * 1.1));
            });
          } else {
            vfx.group.visible = false;
          }

          if (director.cameraShake > 0.004) {
            scene.position.set(
              (Math.random() - 0.5) * director.cameraShake,
              (Math.random() - 0.5) * director.cameraShake * 0.7,
              0
            );
          } else {
            scene.position.multiplyScalar(0.8);
          }
        }
      }

      controls.update();
      renderer.render(scene, camera);
      frameId = requestAnimationFrame(animate);
    };
    animate();

    const handleResize = () => {
      if (!container) return;
      const w = container.clientWidth || 640;
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.setSize(w, height);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      disposed = true;
      if (popupTimeout) window.clearTimeout(popupTimeout);
      cancelAnimationFrame(frameId);
      window.removeEventListener('resize', handleResize);

      arenaHandleRef.current?.dispose();
      arenaHandleRef.current = null;
      disposeRig(scene, pRigRef.current);
      disposeRig(scene, oRigRef.current);
      pRigRef.current = null;
      oRigRef.current = null;

      vfx.smearOuter.geometry.dispose();
      (vfx.smearOuter.material as THREE.Material).dispose();
      vfx.smearInner.geometry.dispose();
      (vfx.smearInner.material as THREE.Material).dispose();
      vfx.ring.geometry.dispose();
      (vfx.ring.material as THREE.Material).dispose();
      vfx.dustPuffs.forEach((pf) => {
        pf.geometry.dispose();
        (pf.material as THREE.Material).dispose();
      });

      controls.dispose();
      celGradient.dispose();
      celGradientRef.current = null;
      sceneRef.current = null;
      rendererRef.current = null;

      renderer.dispose();
      try {
        renderer.forceContextLoss();
      } catch {
        // Ignore if context already lost
      }
      container.replaceChildren();
    };
  }, [mode, heightPx]);

  // 2. ARENA, TRIBUNES, CROWD & JUDGES DESK (Hot-swapped inside the SAME WebGL scene!)
  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;
    arenaHandleRef.current?.dispose();
    const handle = buildMmaOctagonCage(scene, arenaTheme, leagueTier);
    arenaHandleRef.current = handle;
    return () => {
      handle.dispose();
      if (arenaHandleRef.current === handle) {
        arenaHandleRef.current = null;
      }
    };
  }, [arenaTheme, leagueTier, mode, heightPx]);

  // 3. FIGHTER ACTORS & COSMETICS (Hot-swapped inside the SAME WebGL scene — ZERO new WebGL contexts!)
  useEffect(() => {
    const scene = sceneRef.current;
    const celGradient = celGradientRef.current;
    if (!scene || !celGradient) return;

    let cancelled = false;
    loadDfcFighterGltf()
      .then((gltf) => {
        if (cancelled) return;
        disposeRig(scene, pRigRef.current);
        disposeRig(scene, oRigRef.current);
        pRigRef.current = null;
        oRigRef.current = null;
        lastShowcaseClipRef.current = '';

        setClipCount(gltf.animations.length || 80);
        const nextP = buildStylizedBlenderActor(
          gltf,
          primaryRef.current,
          mode === 'showcase',
          celGradient,
          0xe11d48
        );
        pRigRef.current = nextP;
        scene.add(nextP.actor.wrapper);

        if (mode === 'arena' && opponentRef.current) {
          const nextO = buildStylizedBlenderActor(
            gltf,
            opponentRef.current,
            false,
            celGradient,
            0x06b6d4
          );
          oRigRef.current = nextO;
          scene.add(nextO.actor.wrapper);
        }
        setModelLoaded(true);
      })
      .catch(() => {
        // Recover cleanly if asset fetch interrupted
      });

    return () => {
      cancelled = true;
      disposeRig(scene, pRigRef.current);
      disposeRig(scene, oRigRef.current);
      pRigRef.current = null;
      oRigRef.current = null;
    };
  }, [actorCosmeticKey, mode, heightPx]);

  return (
    <div className="dfc-stage-shell" style={{ height: `${heightPx}px` }}>
      <div
        ref={mountRef}
        style={{ width: '100%', height: '100%', cursor: 'grab' }}
        title="Blender 5.3 Cel-3D Oktagon • Fare ile 360° döndür & yakınlaştır"
      />

      {/* Sağ Üst Kamera Açısı, GPU Modu & Spider-Verse Modu Tuşları */}
      <div className="dfc-stage-controls">
        <button
          type="button"
          className={`dfc-cam-chip ${ultraGpuMode ? 'active-cyan' : ''}`}
          onClick={() => setUltraGpuMode((u) => !u)}
          title="Yüksek GPU Kalitesi (HiDPI + Gölge) veya Ultra Akıcı 60FPS Optimizasyon Modu"
        >
          {ultraGpuMode ? 'ULTRA GPU' : 'AKICI 60FPS'}
        </button>
        {mode === 'arena' && (
          <button
            type="button"
            className={`dfc-cam-chip ${spiderVerseStepped ? 'active-cyan' : ''}`}
            onClick={() => setSpiderVerseStepped((s) => !s)}
            title="Spider-Verse 'On Twos' kareli çizgi roman animasyon ritmi"
          >
            {spiderVerseStepped ? '14FPS COMIC' : '30FPS AKICI'}
          </button>
        )}
        {(
          [
            ['elevated_tv', 'ÜST-ÇAPRAZ'],
            ['top_octagon', 'KUŞBAKIŞI'],
            ['cage_closeup', 'YAKIN'],
            ['back_tattoo', 'ARKA / DÖVME'],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => applyCameraPreset(id)}
            className={`dfc-cam-chip ${activePreset === id ? 'active' : ''}`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Vitrin Modu: Anlık Hareket Önizleme Şeridi (Kombo & Özel Vuruşlar!) */}
      {mode === 'showcase' && modelLoaded && (
        <div className="dfc-showcase-anim-bar">
          {(
            [
              ['IdleGuard', 'GARD'],
              ['Combo_JabCrossHook', '1-2-3 KOMBO'],
              ['SupermanPunch', 'SUPERMAN'],
              ['HighKick', 'TEKME'],
              ['WalkoutIntro', 'ÇIKIŞ'],
            ] as const
          ).map(([clipId, label]) => (
            <button
              key={clipId}
              type="button"
              className={`dfc-cam-chip ${showcaseClip === clipId ? 'active' : ''}`}
              onClick={() => setShowcaseClip(clipId)}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {/* Sol Alt Teknik Durum Etiketi */}
      <div className="dfc-stage-status-tag">
        <span className="dfc-dot-live" />
        <span>
          360° OKTAGON •{' '}
          {modelLoaded
            ? `BLENDER 5.3 CEL-3D (${clipCount} KLİP • ${ultraGpuMode ? 'GPU' : '60FPS'})`
            : 'YÜKLENİYOR...'}
        </span>
      </div>

      {/* Çizgi Roman Onomatope Darbe Patlaması */}
      {impactPopup && mode === 'arena' && (
        <div
          key={impactPopup.id}
          className="dfc-comic-onomatopoeia"
          style={{
            left: `${impactPopup.xPct}%`,
            top: `${impactPopup.yPct}%`,
            color: impactPopup.color,
          }}
        >
          {impactPopup.text}
        </div>
      )}

      {/* Kritik Darbe Çizgi Roman Kırmızı Vurgu Çerçevesi */}
      {impactFlash && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            border: '4px solid var(--crimson)',
            boxShadow: 'inset 0 0 36px rgba(255, 30, 66, 0.45)',
            pointerEvents: 'none',
          }}
        />
      )}
    </div>
  );
};
