Shader "DFC/SpiderVerseCelOutline"
{
    Properties
    {
        _BaseColor ("Base Color", Color) = (0.80, 0.56, 0.42, 1)
        _ShadowColor ("Shadow Tint", Color) = (0.14, 0.12, 0.22, 1)
        _RimColor ("Neon Rim Color", Color) = (0.02, 0.80, 0.90, 1)
        _RimPower ("Rim Sharpness", Range(1.0, 8.0)) = 3.2
        _HatchStrength ("Comic Cross-Hatch Strength", Range(0.0, 0.75)) = 0.34
        _OutlineColor ("Comic Ink Outline", Color) = (0.02, 0.02, 0.03, 1)
        _OutlineWidth ("Outline Thickness", Range(0.001, 0.025)) = 0.008
        _TattooTex ("4-Zone Anatomical Tattoo Atlas (RGBA)", 2D) = "black" {}
        _HasTattoo ("Has Active Tattoo", Range(0.0, 1.0)) = 0.0
        _MuscleMap ("Anatomy Muscle Contour Map", 2D) = "gray" {}
        _FatMap ("Anatomy Fat Contour Map", 2D) = "gray" {}
        _LeanMap ("Anatomy Lean Contour Map", 2D) = "gray" {}
        _MuscleWeight ("Muscle Weight", Range(0.0, 1.0)) = 0.25
        _FatWeight ("Fat Weight", Range(0.0, 1.0)) = 0.0
        _LeanWeight ("Lean Weight", Range(0.0, 1.0)) = 0.15
        _BruiseLevel ("Live Match Bruise Level", Range(0.0, 1.0)) = 0.0
        _CutLevel ("Live Match Cut Level", Range(0.0, 1.0)) = 0.0
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Opaque"
            "Queue" = "Geometry"
            "RenderPipeline" = "UniversalPipeline"
        }

        // PASS 1: Unity 6 URP 17 Stepped Cel + GPU 4-Zone Tattoo + Muscle/Fat/Lean Anatomy Lines + Cross-Hatch + Neon Rim
        Pass
        {
            Name "UniversalForward"
            Tags { "LightMode" = "UniversalForward" }
            Cull Back

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_TattooTex);  SAMPLER(sampler_TattooTex);
            TEXTURE2D(_MuscleMap);  SAMPLER(sampler_MuscleMap);
            TEXTURE2D(_FatMap);     SAMPLER(sampler_FatMap);
            TEXTURE2D(_LeanMap);    SAMPLER(sampler_LeanMap);

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _ShadowColor;
                half4 _RimColor;
                half _RimPower;
                half _HatchStrength;
                half4 _OutlineColor;
                half _OutlineWidth;
                half _HasTattoo;
                half _MuscleWeight;
                half _FatWeight;
                half _LeanWeight;
                half _BruiseLevel;
                half _CutLevel;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
                float2 uv         : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
                float3 normalWS    : TEXCOORD0;
                float3 viewDirWS   : TEXCOORD1;
                float2 uv          : TEXCOORD2;
            };

            Varyings Vert(Attributes IN)
            {
                Varyings OUT;
                VertexPositionInputs posInputs = GetVertexPositionInputs(IN.positionOS.xyz);
                OUT.positionHCS = posInputs.positionCS;
                OUT.normalWS = TransformObjectToWorldNormal(IN.normalOS);
                OUT.viewDirWS = GetWorldSpaceNormalizeViewDir(posInputs.positionWS);
                OUT.uv = IN.uv;
                return OUT;
            }

            half4 Frag(Varyings IN) : SV_Target
            {
                half3 albedo = _BaseColor.rgb;

                // GPU Anatomical Body Contour Lines (Muscle 6-pack/veins, Fat folds, Lean ribs!)
                half mDelta = (SAMPLE_TEXTURE2D(_MuscleMap, sampler_MuscleMap, IN.uv).r - 0.5h) * _MuscleWeight * 1.45h;
                half fDelta = (SAMPLE_TEXTURE2D(_FatMap, sampler_FatMap, IN.uv).r - 0.5h) * _FatWeight * 1.25h;
                half lDelta = (SAMPLE_TEXTURE2D(_LeanMap, sampler_LeanMap, IN.uv).r - 0.5h) * _LeanWeight * 1.35h;
                half anatShift = clamp(mDelta + fDelta + lDelta, -0.45h, 0.32h);
                albedo = saturate(albedo * (1.0h + anatShift));

                // GPU 4-Zone Photoshop Tattoo Overlay (Chest, Back, Left/Right Sleeves)
                if (_HasTattoo > 0.5h)
                {
                    half4 tat = SAMPLE_TEXTURE2D(_TattooTex, sampler_TattooTex, IN.uv);
                    albedo = lerp(albedo, tat.rgb, saturate(tat.a * 0.94h));
                }

                // Live Fight Trauma Shader (Cheek/Rib Bruise & Brow Cut Mark!)
                if (_BruiseLevel > 0.02h)
                {
                    float bruiseNoise = sin(IN.uv.x * 28.0) * cos(IN.uv.y * 34.0);
                    half bruiseMask = smoothstep(0.15h, 0.85h, half(bruiseNoise * 0.5 + 0.5)) * _BruiseLevel;
                    albedo = lerp(albedo, half3(0.32h, 0.14h, 0.26h), bruiseMask * 0.52h);
                }
                if (_CutLevel > 0.05h)
                {
                    half cutBand = smoothstep(0.018h, 0.002h, abs(IN.uv.y - 0.56h)) * smoothstep(0.045h, 0.01h, abs(IN.uv.x - 0.50h));
                    albedo = lerp(albedo, half3(0.68h, 0.06h, 0.10h), cutBand * _CutLevel);
                }

                half3 n = normalize(IN.normalWS);
                Light mainLight = GetMainLight();
                half ndl = dot(n, normalize(mainLight.direction));

                // DfovzGjCRTP Warm Terracotta -> Crimson Indigo 3-Band Graphic-Novel Ramp
                half band = ndl > 0.42h ? 1.0h : (ndl > 0.05h ? 0.66h : 0.28h);
                half3 warmShadow = lerp(_ShadowColor.rgb, half3(0.30h, 0.17h, 0.25h), 0.55h);
                half3 col = lerp(warmShadow * albedo * 1.45h, albedo * mainLight.color, band);

                // @dorti.co / @black_margin_ screen-space pen-and-ink cross-hatching + halftone dots
                half lum = dot(col, half3(0.299h, 0.587h, 0.114h));
                if (_HatchStrength > 0.01h && lum < 0.54h)
                {
                    float2 sp = IN.positionHCS.xy;
                    half shadowMask = smoothstep(0.54h, 0.16h, lum);
                    half h1 = smoothstep(0.55h, 0.85h, sin((sp.x + sp.y) * 0.90));
                    half h2 = smoothstep(0.62h, 0.90h, sin((sp.x - sp.y) * 0.90));
                    half deepMask = smoothstep(0.32h, 0.12h, lum);
                    float2 cell = frac(sp / 6.0) - 0.5;
                    half dotMask = 1.0h - smoothstep(0.18h, 0.28h, length(cell));
                    half ink = (h1 * 0.50h + h2 * deepMask * 0.45h + dotMask * 0.22h) * shadowMask * _HatchStrength;
                    col *= (1.0h - saturate(ink));
                }

                // Stepped Neon Cyan / Crimson Fresnel Rim Light
                half ndv = saturate(dot(n, normalize(IN.viewDirWS)));
                half fresnel = pow(1.0h - ndv, _RimPower);
                half rimStep = smoothstep(0.56h, 0.70h, fresnel);
                col += _RimColor.rgb * rimStep * 0.62h;

                return half4(col, 1.0h);
            }
            ENDHLSL
        }

        // PASS 2: URP Normal-Extruded Inverted-Hull Black Comic Ink Outline (SRP Batcher CBUFFER aligned!)
        Pass
        {
            Name "DFC_InkOutline"
            Tags { "LightMode" = "SRPDefaultUnlit" }
            Cull Front

            HLSLPROGRAM
            #pragma vertex VertOutline
            #pragma fragment FragOutline

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _ShadowColor;
                half4 _RimColor;
                half _RimPower;
                half _HatchStrength;
                half4 _OutlineColor;
                half _OutlineWidth;
                half _HasTattoo;
                half _MuscleWeight;
                half _FatWeight;
                half _LeanWeight;
                half _BruiseLevel;
                half _CutLevel;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
            };

            Varyings VertOutline(Attributes IN)
            {
                Varyings OUT;
                float3 extrudedOS = IN.positionOS.xyz + normalize(IN.normalOS) * _OutlineWidth;
                OUT.positionHCS = TransformObjectToHClip(extrudedOS);
                return OUT;
            }

            half4 FragOutline(Varyings IN) : SV_Target
            {
                return _OutlineColor;
            }
            ENDHLSL
        }
    }
}
