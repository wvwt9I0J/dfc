// ============================================================================
// DFC v5.0 — GPU CEL + 4-ZONE PHOTOSHOP TATTOO + MUSCLE/FAT/LEAN ANATOMY SHADER
// - Permanently fixes glTF flipY=false UV alignment so chest/back/arm tattoos
//   are 100% crisp and visible at all times!
// - Blends 3 GPU anatomy contour maps (Muscle / Fat / Lean) directly in the
//   fragment shader at 0ms CPU overhead!
// - Fully preserves Three.js USE_SKINNING & USE_MORPHTARGETS via onBeforeCompile!
// - Supports 8 stylized fight-shorts textures + cross-hatch/halftone + ink outline.
// ============================================================================
import * as THREE from 'three';
import type { FighterCosmetics } from '../../types/game';

export interface BodyAnatomyUniformHandle {
  uMuscleWeight: { value: number };
  uFatWeight: { value: number };
  uLeanWeight: { value: number };
  uHasTattoo: { value: number };
  uBruiseLevel: { value: number };
  uCutLevel: { value: number };
}

// Shared decoded HTMLImageElement cache (safe across multiple WebGLRenderer contexts;
// each renderer creates its own lightweight THREE.Texture referencing the cached Image!)
const decodedImageCache = new Map<string, Promise<HTMLImageElement>>();

function loadCachedImage(url: string): Promise<HTMLImageElement> {
  let prom = decodedImageCache.get(url);
  if (!prom) {
    prom = new Promise<HTMLImageElement>((resolve, reject) => {
      if (typeof Image === 'undefined') {
        reject(new Error('Image API unavailable'));
        return;
      }
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => resolve(img);
      img.onerror = (err) => reject(err);
      img.src = url;
    });
    decodedImageCache.set(url, prom);
  }
  return prom;
}

function createSolidDataTexture(r: number, g: number, b: number, a: number): THREE.DataTexture {
  const data = new Uint8Array([r, g, b, a]);
  const tex = new THREE.DataTexture(data, 1, 1, THREE.RGBAFormat);
  tex.flipY = false;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Loads a Blender/Photoshop PNG texture with glTF-compliant `flipY = false` into a
 * per-renderer THREE.Texture so multiple WebGL contexts (Showcase + Fight Modal) never clash.
 */
function createAsyncGltfTexture(
  url: string,
  isSRGB: boolean,
  fallbackRgba: [number, number, number, number],
  onLoaded?: (tex: THREE.Texture) => void
): THREE.Texture {
  const fallback = createSolidDataTexture(
    fallbackRgba[0],
    fallbackRgba[1],
    fallbackRgba[2],
    fallbackRgba[3]
  );

  if (typeof Image !== 'undefined') {
    loadCachedImage(url)
      .then((img) => {
        const tex = new THREE.Texture(img);
        tex.flipY = false; // CRITICAL for Blender glTF 2.0 TEXCOORD_0 alignment!
        tex.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace;
        tex.wrapS = THREE.ClampToEdgeWrapping;
        tex.wrapT = THREE.ClampToEdgeWrapping;
        tex.anisotropy = 4;
        tex.needsUpdate = true;
        onLoaded?.(tex);
      })
      .catch(() => {
        // Keep clean neutral fallback silently in non-DOM/test environments
      });
  }

  return fallback;
}

export function createSteppedCelGradient(): THREE.DataTexture {
  // DfovzGjCRTP crisp 3-tone graphic-novel shadow ramp: warm crimson-indigo shadow -> midtone -> highlight
  const data = new Uint8Array([
    86, 56, 74, 255,    // Deep crimson-indigo comic shadow
    194, 168, 160, 255, // Warm terracotta midtone band
    255, 255, 255, 255, // Crisp graphic-novel highlight
  ]);
  const tex = new THREE.DataTexture(data, 3, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

export function createComicAssetTexture(
  url: string,
  ownedTextures: THREE.Texture[],
  onReady?: (tex: THREE.Texture) => void
): THREE.Texture {
  const placeholder = createSolidDataTexture(255, 255, 255, 255);
  ownedTextures.push(placeholder);
  createAsyncGltfTexture(url, true, [255, 255, 255, 255], (tex) => {
    ownedTextures.push(tex);
    onReady?.(tex);
  });
  return placeholder;
}

/**
 * Custom Spider-Verse / @dorti.co Cel + Screen-Space Cross-Hatching + Halftone + Neon Rim material.
 */
export function createComicCelMaterial(opts: {
  color: string | number;
  gradientMap: THREE.DataTexture;
  rimColor: number;
  rimStrength?: number;
  hatchStrength?: number;
  map?: THREE.Texture | null;
  doubleSided?: boolean;
}): THREE.MeshToonMaterial {
  const mat = new THREE.MeshToonMaterial({
    color: new THREE.Color(opts.color),
    gradientMap: opts.gradientMap,
    map: opts.map ?? null,
    side: opts.doubleSided ? THREE.DoubleSide : THREE.FrontSide,
  });

  const rimVec = new THREE.Color(opts.rimColor);
  const rimStrength = opts.rimStrength ?? 0.55;
  const hatchStrength = opts.hatchStrength ?? 0.30;

  mat.customProgramCacheKey = () =>
    `dfc-cel-comic-v5-${rimStrength.toFixed(2)}-${hatchStrength.toFixed(2)}`;

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uRimColor = { value: rimVec };
    shader.uniforms.uRimStrength = { value: rimStrength };
    shader.uniforms.uHatchStrength = { value: hatchStrength };

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform vec3 uRimColor;
        uniform float uRimStrength;
        uniform float uHatchStrength;`
      )
      .replace(
        '#include <dithering_fragment>',
        `
        // 1. Sharp stepped comic Fresnel rim-light (@black_margin_ cyan/crimson edge glow)
        vec3 nView = normalize(vNormal);
        vec3 vDir = normalize(vViewPosition);
        float fresnel = 1.0 - clamp(dot(nView, vDir), 0.0, 1.0);
        float rimStep = smoothstep(0.60, 0.72, fresnel);
        gl_FragColor.rgb += uRimColor * rimStep * uRimStrength;

        // 2. @dorti.co / Spider-Verse pen-and-ink cross-hatching + halftone dots in shadow zones
        float lum = dot(gl_FragColor.rgb, vec3(0.299, 0.587, 0.114));
        if (uHatchStrength > 0.01 && lum < 0.52) {
          float shadowFactor = smoothstep(0.52, 0.18, lum);
          float h1 = smoothstep(0.55, 0.85, sin((gl_FragCoord.x + gl_FragCoord.y) * 0.95));
          float h2 = smoothstep(0.62, 0.90, sin((gl_FragCoord.x - gl_FragCoord.y) * 0.95));
          float deepMask = smoothstep(0.32, 0.12, lum);
          vec2 cell = fract(gl_FragCoord.xy / 6.0) - 0.5;
          float dotMask = 1.0 - smoothstep(0.18, 0.28, length(cell));
          float inkDarken = (h1 * 0.52 + h2 * deepMask * 0.45 + dotMask * 0.22) * shadowFactor * uHatchStrength;
          gl_FragColor.rgb *= (1.0 - clamp(inkDarken, 0.0, 0.58));
        }

        #include <dithering_fragment>`
      );
  };

  return mat;
}

/**
 * DFC v5.0 GPU Fighter Body Cel Material:
 * Blends 3 anatomical body contour maps (Muscle 6-pack/veins, Fat belly folds, Lean rib/oblique lines)
 * AND the 4-Zone Photoshop Tattoo Atlas directly inside the GPU fragment shader!
 */
export function createFighterBodyCelMaterial(opts: {
  cosmetics: FighterCosmetics;
  gradientMap: THREE.DataTexture;
  rimColor: number;
  initialMuscleWeight: number;
  initialFatWeight: number;
  initialLeanWeight: number;
  ownedTextures: THREE.Texture[];
}): {
  material: THREE.MeshToonMaterial;
  anatomyUniforms: BodyAnatomyUniformHandle;
} {
  // 1x1 white base map guarantees Three.js enables USE_UV & declares attribute `uv` cleanly!
  const whiteBaseTex = createSolidDataTexture(255, 255, 255, 255);
  opts.ownedTextures.push(whiteBaseTex);

  const mat = new THREE.MeshToonMaterial({
    color: new THREE.Color(opts.cosmetics.skinTone),
    gradientMap: opts.gradientMap,
    map: whiteBaseTex,
    side: THREE.FrontSide,
  });

  const rimVec = new THREE.Color(opts.rimColor);
  const rimStrength = 0.56;
  const hatchStrength = 0.22;

  const uTattooMap = { value: createSolidDataTexture(0, 0, 0, 0) as THREE.Texture };
  const uBodyInkMap = { value: createSolidDataTexture(255, 255, 255, 255) as THREE.Texture };
  const uMuscleMap = { value: createSolidDataTexture(128, 128, 128, 255) as THREE.Texture };
  const uFatMap = { value: createSolidDataTexture(128, 128, 128, 255) as THREE.Texture };
  const uLeanMap = { value: createSolidDataTexture(128, 128, 128, 255) as THREE.Texture };
  opts.ownedTextures.push(
    uTattooMap.value,
    uBodyInkMap.value,
    uMuscleMap.value,
    uFatMap.value,
    uLeanMap.value
  );

  const hasTat = opts.cosmetics.tattooStyle !== 'none';
  const anatomyUniforms: BodyAnatomyUniformHandle = {
    uMuscleWeight: { value: opts.initialMuscleWeight },
    uFatWeight: { value: opts.initialFatWeight },
    uLeanWeight: { value: opts.initialLeanWeight },
    uHasTattoo: { value: 0.0 },
    uBruiseLevel: { value: 0.0 },
    uCutLevel: { value: 0.0 },
  };

  // Load DfovzGjCRTP body comic linework + 3 GPU Anatomy Maps (flipY = false)
  createAsyncGltfTexture('./textures/comic/body_comic_ink.png', true, [255, 255, 255, 255], (tex) => {
    uBodyInkMap.value = tex;
    opts.ownedTextures.push(tex);
  });
  createAsyncGltfTexture('./textures/anatomy/anatomy_muscle.png', false, [128, 128, 128, 255], (tex) => {
    uMuscleMap.value = tex;
    opts.ownedTextures.push(tex);
  });
  createAsyncGltfTexture('./textures/anatomy/anatomy_fat.png', false, [128, 128, 128, 255], (tex) => {
    uFatMap.value = tex;
    opts.ownedTextures.push(tex);
  });
  createAsyncGltfTexture('./textures/anatomy/anatomy_lean.png', false, [128, 128, 128, 255], (tex) => {
    uLeanMap.value = tex;
    opts.ownedTextures.push(tex);
  });

  // Load Chosen 4-Zone Photoshop Tattoo PNG (RGBA sRGB, flipY = false!)
  if (hasTat) {
    const tatUrl = `./textures/tattoos/${opts.cosmetics.tattooStyle}.png`;
    createAsyncGltfTexture(tatUrl, true, [0, 0, 0, 0], (tex) => {
      uTattooMap.value = tex;
      anatomyUniforms.uHasTattoo.value = 1.0;
      opts.ownedTextures.push(tex);
    });
  }

  mat.customProgramCacheKey = () => 'dfc-body-gpu-tattoo-anatomy-v6';

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uRimColor = { value: rimVec };
    shader.uniforms.uRimStrength = { value: rimStrength };
    shader.uniforms.uHatchStrength = { value: hatchStrength };
    shader.uniforms.uTattooMap = uTattooMap;
    shader.uniforms.uBodyInkMap = uBodyInkMap;
    shader.uniforms.uMuscleMap = uMuscleMap;
    shader.uniforms.uFatMap = uFatMap;
    shader.uniforms.uLeanMap = uLeanMap;
    shader.uniforms.uMuscleWeight = anatomyUniforms.uMuscleWeight;
    shader.uniforms.uFatWeight = anatomyUniforms.uFatWeight;
    shader.uniforms.uLeanWeight = anatomyUniforms.uLeanWeight;
    shader.uniforms.uHasTattoo = anatomyUniforms.uHasTattoo;
    shader.uniforms.uBruiseLevel = anatomyUniforms.uBruiseLevel;
    shader.uniforms.uCutLevel = anatomyUniforms.uCutLevel;

    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 vDfcUv;`
      )
      .replace(
        '#include <uv_vertex>',
        `#include <uv_vertex>
        vDfcUv = uv;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 vDfcUv;
        uniform vec3 uRimColor;
        uniform float uRimStrength;
        uniform float uHatchStrength;
        uniform sampler2D uTattooMap;
        uniform sampler2D uBodyInkMap;
        uniform sampler2D uMuscleMap;
        uniform sampler2D uFatMap;
        uniform sampler2D uLeanMap;
        uniform float uMuscleWeight;
        uniform float uFatWeight;
        uniform float uLeanWeight;
        uniform float uHasTattoo;
        uniform float uBruiseLevel;
        uniform float uCutLevel;`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        // 1. Live GPU Muscle / Fat / Lean Anatomical Contour Shading + DfovzGjCRTP Ink Linework
        vec3 bodyInk = texture2D(uBodyInkMap, vDfcUv).rgb;
        float mDelta = (texture2D(uMuscleMap, vDfcUv).r - 0.5) * uMuscleWeight * 1.65;
        float fDelta = (texture2D(uFatMap, vDfcUv).r - 0.5) * uFatWeight * 1.45;
        float lDelta = (texture2D(uLeanMap, vDfcUv).r - 0.5) * uLeanWeight * 1.50;
        float anatShift = clamp(mDelta + fDelta + lDelta, -0.50, 0.34);
        diffuseColor.rgb = clamp(diffuseColor.rgb * bodyInk * (1.0 + anatShift), 0.0, 1.0);

        // 2. Live Match Trauma (Rib & Shoulder Bruises + Cut Accent)
        if (uBruiseLevel > 0.02) {
          float bNoise = sin(vDfcUv.x * 28.0) * cos(vDfcUv.y * 34.0);
          float bMask = smoothstep(0.18, 0.85, bNoise * 0.5 + 0.5) * uBruiseLevel;
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.32, 0.13, 0.26), bMask * 0.48);
        }
        if (uCutLevel > 0.04) {
          float cBand = smoothstep(0.025, 0.004, abs(vDfcUv.y - 0.78)) * smoothstep(0.05, 0.01, abs(vDfcUv.x - 0.25));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.68, 0.06, 0.10), cBand * uCutLevel * 0.7);
        }

        // 3. Vivid 4-Zone Photoshop Tattoo Ink Overlay (Chest, Back, Left & Right Sleeves!)
        if (uHasTattoo > 0.5) {
          vec4 tat = texture2D(uTattooMap, vDfcUv);
          float inkAlpha = clamp(tat.a * 0.95, 0.0, 1.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, tat.rgb, inkAlpha);
        }`
      )
      .replace(
        '#include <dithering_fragment>',
        `
        // 3. Stepped comic Fresnel rim-light
        vec3 nView = normalize(vNormal);
        vec3 vDir = normalize(vViewPosition);
        float fresnel = 1.0 - clamp(dot(nView, vDir), 0.0, 1.0);
        float rimStep = smoothstep(0.60, 0.72, fresnel);
        gl_FragColor.rgb += uRimColor * rimStep * uRimStrength;

        // 4. @dorti.co cross-hatch & halftone shading in deep shadow bands
        float lum = dot(gl_FragColor.rgb, vec3(0.299, 0.587, 0.114));
        if (uHatchStrength > 0.01 && lum < 0.48) {
          float shadowFactor = smoothstep(0.48, 0.16, lum);
          float h1 = smoothstep(0.56, 0.86, sin((gl_FragCoord.x + gl_FragCoord.y) * 0.95));
          float h2 = smoothstep(0.64, 0.90, sin((gl_FragCoord.x - gl_FragCoord.y) * 0.95));
          float deepMask = smoothstep(0.28, 0.10, lum);
          vec2 cell = fract(gl_FragCoord.xy / 6.0) - 0.5;
          float dotMask = 1.0 - smoothstep(0.18, 0.28, length(cell));
          float inkDarken = (h1 * 0.46 + h2 * deepMask * 0.42 + dotMask * 0.20) * shadowFactor * uHatchStrength;
          gl_FragColor.rgb *= (1.0 - clamp(inkDarken, 0.0, 0.50));
        }

        #include <dithering_fragment>`
      );
  };

  return { material: mat, anatomyUniforms };
}

/**
 * DFC v6.0 Head/Face Comic Shader (`Mat_HeadSkin`):
 * Blends fighter skinTone with `./textures/comic/face_comic_map.png` (shaved-sides fade,
 * cheekbone pen hatching, ear contour & SCM neck tendons) + live cheek bruise & brow cut!
 */
export function createFighterHeadComicMaterial(opts: {
  skinTone: string;
  gradientMap: THREE.DataTexture;
  rimColor: number;
  anatomyUniforms: BodyAnatomyUniformHandle;
  ownedTextures: THREE.Texture[];
}): THREE.MeshToonMaterial {
  const whiteBase = createSolidDataTexture(255, 255, 255, 255);
  const uFaceMap = { value: createSolidDataTexture(255, 255, 255, 255) as THREE.Texture };
  opts.ownedTextures.push(whiteBase, uFaceMap.value);

  const mat = new THREE.MeshToonMaterial({
    color: new THREE.Color(opts.skinTone),
    gradientMap: opts.gradientMap,
    map: whiteBase,
    side: THREE.FrontSide,
  });

  createAsyncGltfTexture('./textures/comic/face_comic_map.png', true, [255, 255, 255, 255], (tex) => {
    uFaceMap.value = tex;
    opts.ownedTextures.push(tex);
  });

  const rimVec = new THREE.Color(opts.rimColor);
  mat.customProgramCacheKey = () => 'dfc-head-comic-v6';
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uRimColor = { value: rimVec };
    shader.uniforms.uFaceMap = uFaceMap;
    shader.uniforms.uBruiseLevel = opts.anatomyUniforms.uBruiseLevel;
    shader.uniforms.uCutLevel = opts.anatomyUniforms.uCutLevel;

    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec2 vHeadUv;`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>\nvHeadUv = uv;`);

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 vHeadUv;
        uniform vec3 uRimColor;
        uniform sampler2D uFaceMap;
        uniform float uBruiseLevel;
        uniform float uCutLevel;`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        vec3 faceInk = texture2D(uFaceMap, vHeadUv).rgb;
        diffuseColor.rgb = clamp(diffuseColor.rgb * faceInk, 0.0, 1.0);
        if (uBruiseLevel > 0.02) {
          float cheekD = smoothstep(0.08, 0.01, length(vHeadUv - vec2(0.41, 0.42))) + smoothstep(0.08, 0.01, length(vHeadUv - vec2(0.59, 0.42)));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.36, 0.14, 0.28), clamp(cheekD, 0.0, 1.0) * uBruiseLevel * 0.72);
        }
        if (uCutLevel > 0.04) {
          float browCut = smoothstep(0.024, 0.003, abs(vHeadUv.y - 0.59)) * smoothstep(0.055, 0.01, abs(vHeadUv.x - 0.56));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.75, 0.05, 0.09), browCut * uCutLevel);
        }`
      )
      .replace(
        '#include <dithering_fragment>',
        `
        vec3 nH = normalize(vNormal);
        vec3 vH = normalize(vViewPosition);
        float fRim = smoothstep(0.58, 0.72, 1.0 - clamp(dot(nH, vH), 0.0, 1.0));
        gl_FragColor.rgb += uRimColor * fRim * 0.62;
        #include <dithering_fragment>`
      );
  };
  return mat;
}

/**
 * Normal-extruded Inverted-Hull Ink Outline Material (skeleton + morph target synced).
 */
export function createSkinnedInkOutlineMaterial(
  thickness = 0.0082,
  inkHex = 0x05060a
): THREE.MeshBasicMaterial {
  const mat = new THREE.MeshBasicMaterial({
    color: inkHex,
    side: THREE.BackSide,
  });

  mat.customProgramCacheKey = () => `dfc-ink-outline-v5-${thickness.toFixed(4)}`;

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uOutlineThickness = { value: thickness };

    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform float uOutlineThickness;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vec3 dfcOutlineNorm = normalize(normal);`
      )
      .replace(
        '#include <morphtarget_vertex>',
        `#include <morphtarget_vertex>
        transformed += dfcOutlineNorm * uOutlineThickness;`
      );
  };

  return mat;
}

/**
 * Generates 8 crisp stylized fight-shorts pattern textures with glTF flipY=false compliance:
 * muay_web, mexican_mma, vale_tudo, terracotta_kb, noir_gold, tiger_thai, camo_cage, samurai_oni
 */
export function createShortsPatternTexture(cosmetics: FighterCosmetics): THREE.CanvasTexture | null {
  if (typeof document === 'undefined') return null;

  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  ctx.fillStyle = cosmetics.shortsPrimaryColor;
  ctx.fillRect(0, 0, 512, 256);

  ctx.strokeStyle = cosmetics.shortsAccentColor;
  ctx.fillStyle = cosmetics.shortsAccentColor;

  if (cosmetics.shortsStyle === 'muay_web') {
    ctx.lineWidth = 4;
    ctx.globalAlpha = 0.88;
    for (let x = 32; x < 512; x += 64) {
      ctx.beginPath();
      ctx.moveTo(x, 40);
      ctx.lineTo(x + 32, 215);
      ctx.moveTo(x + 32, 40);
      ctx.lineTo(x, 215);
      ctx.stroke();
    }
    ctx.fillRect(0, 118, 512, 16);
  } else if (cosmetics.shortsStyle === 'mexican_mma') {
    ctx.lineWidth = 7;
    ctx.beginPath();
    for (let x = 0; x <= 512; x += 32) {
      ctx.lineTo(x, x % 64 === 0 ? 105 : 155);
    }
    ctx.stroke();
    ctx.fillRect(0, 190, 512, 18);
  } else if (cosmetics.shortsStyle === 'terracotta_kb') {
    ctx.globalAlpha = 0.92;
    for (let x = -64; x < 576; x += 72) {
      ctx.beginPath();
      ctx.moveTo(x, 256);
      ctx.lineTo(x + 28, 256);
      ctx.lineTo(x + 92, 0);
      ctx.lineTo(x + 64, 0);
      ctx.closePath();
      ctx.fill();
    }
  } else if (cosmetics.shortsStyle === 'noir_gold') {
    ctx.lineWidth = 6;
    ctx.strokeRect(18, 34, 476, 188);
    ctx.fillRect(236, 34, 40, 188);
  } else if (cosmetics.shortsStyle === 'tiger_thai') {
    // Organic bold Muay Thai tiger claw stripes
    ctx.globalAlpha = 0.94;
    for (let i = 0; i < 9; i++) {
      const bx = i * 58;
      ctx.beginPath();
      ctx.moveTo(bx, 18);
      ctx.quadraticCurveTo(bx + 34, 96, bx + 12, 175);
      ctx.quadraticCurveTo(bx + 42, 212, bx + 20, 246);
      ctx.lineTo(bx + 38, 246);
      ctx.quadraticCurveTo(bx + 54, 170, bx + 26, 98);
      ctx.quadraticCurveTo(bx + 48, 48, bx + 18, 18);
      ctx.closePath();
      ctx.fill();
    }
  } else if (cosmetics.shortsStyle === 'camo_cage') {
    // Sharp angular tactical urban/cage camo polygons
    const blobs = [
      [30, 40, 95, 55],
      [165, 25, 110, 62],
      [320, 50, 125, 58],
      [85, 130, 120, 68],
      [250, 145, 115, 65],
      [410, 135, 92, 72],
    ];
    ctx.globalAlpha = 0.82;
    for (const [x, y, w, h] of blobs) {
      ctx.beginPath();
      ctx.moveTo(x, y + h * 0.35);
      ctx.lineTo(x + w * 0.45, y);
      ctx.lineTo(x + w, y + h * 0.25);
      ctx.lineTo(x + w * 0.8, y + h);
      ctx.lineTo(x + w * 0.15, y + h * 0.85);
      ctx.closePath();
      ctx.fill();
    }
    ctx.fillStyle = '#09090b';
    ctx.globalAlpha = 0.55;
    ctx.fillRect(0, 112, 512, 12);
  } else if (cosmetics.shortsStyle === 'samurai_oni') {
    // Japanese Seigaiha wave arcs + crimson-gold battle crest band
    ctx.lineWidth = 4;
    ctx.globalAlpha = 0.90;
    for (let row = 0; row < 4; row++) {
      for (let col = 0; col < 9; col++) {
        const cx = col * 64 + (row % 2 === 0 ? 0 : 32);
        const cy = 62 + row * 52;
        for (const r of [14, 24, 34]) {
          ctx.beginPath();
          ctx.arc(cx, cy, r, Math.PI, Math.PI * 2);
          ctx.stroke();
        }
      }
    }
    ctx.fillRect(0, 18, 512, 16);
    ctx.fillRect(0, 222, 512, 16);
  } else {
    // Vale Tudo minimal aggressive side bars
    ctx.fillRect(110, 0, 22, 256);
    ctx.fillRect(380, 0, 22, 256);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.flipY = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.needsUpdate = true;
  return tex;
}
