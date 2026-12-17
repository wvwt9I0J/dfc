// ============================================================================
// DFC SUPABASE & GO AUTHORITATIVE SERVER CLIENT
// GitHub Hedef Hesap: https://github.com/wvwt9I0J
// Güvenlik: Yalnızca Publishable Key kullanılır (Secret Key istemcide asla bulunmaz).
// ============================================================================
import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import type {
  CareerState,
  FighterCosmetics,
  FighterProfile,
  FighterStats,
  OpponentFighter,
} from '../types/game';
import type { Database, Json } from '../types/supabase';

const SUPABASE_URL = (import.meta.env.VITE_SUPABASE_URL as string | undefined) ?? '';

const SUPABASE_PUBLISHABLE_KEY =
  (import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY as string | undefined) ??
  (import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined) ??
  '';

const GO_SERVER_URL =
  (import.meta.env.VITE_GO_SERVER_URL as string | undefined) ?? 'http://127.0.0.1:8787';

export const supabase: SupabaseClient<Database> | null =
  SUPABASE_URL && SUPABASE_PUBLISHABLE_KEY
    ? createClient<Database>(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
        auth: {
          persistSession: true,
          autoRefreshToken: true,
        },
      })
    : null;

export function isSupabaseConfigured(): boolean {
  return Boolean(supabase);
}

export interface LiveCloudRival {
  coachHandle: string;
  elo: number;
  wins: number;
  losses: number;
  weightClass: string;
  fighter: OpponentFighter;
}

export async function fetchLiveSupabaseRivals(): Promise<{
  connected: boolean;
  rivals: LiveCloudRival[];
  orgCount: number;
}> {
  if (!supabase) {
    return { connected: false, rivals: [], orgCount: 0 };
  }
  try {
    const [rivalsRes, orgsRes] = await Promise.all([
      supabase
        .from('online_arena_rivals')
        .select('*')
        .order('elo_rating', { ascending: false })
        .limit(12),
      supabase.from('organizations_catalog').select('tier'),
    ]);

    if (rivalsRes.error || !rivalsRes.data) {
      return { connected: false, rivals: [], orgCount: 0 };
    }

    const mapped: LiveCloudRival[] = rivalsRes.data.map((row) => ({
      coachHandle: row.coach_handle,
      elo: row.elo_rating,
      wins: row.wins,
      losses: row.losses,
      weightClass: row.weight_class,
      fighter: {
        id: `sb_rival_${row.id}`,
        name: row.fighter_name,
        nickname: row.nickname,
        orgTier: 3,
        kind: 'ranked',
        requiredReputation: 0,
        rewardSp: 4,
        rewardRep: 0,
        archetype: 'hybrid_champion',
        heightCm: row.height_cm,
        weightKg: Number(row.weight_kg),
        musclePct: Number(row.muscle_pct),
        bodyFatPct: Number(row.body_fat_pct),
        stance: row.stance === 'southpaw' ? 'southpaw' : 'orthodox',
        unlockedSkills: Array.isArray(row.unlocked_skills)
          ? (row.unlocked_skills as string[])
          : ['box_jab_cross'],
        stats: (row.stats as unknown as FighterStats) ?? {
          striking: 65,
          grappling: 60,
          wrestling: 60,
          cardio: 65,
          chin: 65,
          speed: 65,
        },
        cosmetics: (row.cosmetics as unknown as FighterCosmetics) ?? {
          skinTone: '#cf9672',
          hairStyle: 'buzz',
          hairColor: '#111111',
          tattooStyle: 'none',
          shortsStyle: 'noir_gold',
          shortsPrimaryColor: '#09090b',
          shortsAccentColor: '#ffffff',
          gloveColor: '#ff2a2a',
          walkoutHoodie: false,
        },
        scoutReport: row.scout_report,
        coachCounterTip: row.coach_counter_tip,
      },
    }));

    return {
      connected: true,
      rivals: mapped,
      orgCount: orgsRes.data?.length ?? 3,
    };
  } catch {
    return { connected: false, rivals: [], orgCount: 0 };
  }
}

export async function signInWithGitHub(): Promise<{ ok: boolean; message: string }> {
  if (!supabase) {
    return { ok: false, message: 'Supabase istemcisi yapılandırılmadı.' };
  }
  const { error } = await supabase.auth.signInWithOAuth({
    provider: 'github',
    options: {
      redirectTo: window.location.origin,
    },
  });
  if (error) {
    return {
      ok: false,
      message: `GitHub OAuth uyarısı: ${error.message} (Supabase Dashboard -> Auth -> Providers -> GitHub aktif edilmelidir).`,
    };
  }
  return { ok: true, message: 'GitHub OAuth yönlendirmesi başlatıldı...' };
}

export async function syncFighterToSupabaseCloud(
  fighter: FighterProfile,
  career: CareerState
): Promise<{ ok: boolean; message: string }> {
  if (!supabase) {
    return { ok: false, message: 'Supabase istemcisi bulunamadı.' };
  }
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    return {
      ok: false,
      message:
        'Buluta dövüşçü kaydetmek için önce GitHub OAuth ile koç oturumu açmalısın (RLS koruması aktif).',
    };
  }

  const safeUsername =
    (user.user_metadata?.user_name as string | undefined)?.replace(/[^A-Za-z0-9_.-]/g, '') ||
    `coach_${user.id.slice(0, 8)}`;

  const { error: profileErr } = await supabase.from('coach_profiles').upsert(
    {
      id: user.id,
      username: safeUsername.slice(0, 28),
      github_handle: safeUsername,
    },
    { onConflict: 'id' }
  );

  if (profileErr) {
    return { ok: false, message: `Koç profili senkronizasyon hatası: ${profileErr.message}` };
  }

  const { data: existingFighters } = await supabase
    .from('fighters')
    .select('id')
    .eq('coach_id', user.id)
    .limit(1);

  const fighterPayload = {
    coach_id: user.id,
    name: fighter.name,
    nickname: fighter.nickname,
    stance: fighter.stance,
    height_cm: fighter.heightCm,
    natural_weight_kg: fighter.naturalWeightKg,
    weight_kg: fighter.weightKg,
    reach_cm: fighter.reachCm,
    muscle_pct: fighter.musclePct,
    body_fat_pct: fighter.bodyFatPct,
    rest_pct: fighter.restPct,
    cns_fatigue: fighter.cnsFatigue,
    active_diet: fighter.activeDiet,
    skill_points: fighter.skillPoints,
    skill_mastery_xp: fighter.skillMasteryXp,
    unlocked_skills: fighter.unlockedSkills as unknown as Json,
    cosmetics: fighter.cosmetics as unknown as Json,
    stats: fighter.stats as unknown as Json,
  };

  let remoteFighterId: number | null = existingFighters?.[0]?.id ?? null;
  if (remoteFighterId) {
    const { error: updErr } = await supabase
      .from('fighters')
      .update(fighterPayload)
      .eq('id', remoteFighterId);
    if (updErr) return { ok: false, message: `Dövüşçü güncelleme hatası: ${updErr.message}` };
  } else {
    const { data: insData, error: insErr } = await supabase
      .from('fighters')
      .insert(fighterPayload)
      .select('id')
      .single();
    if (insErr || !insData) {
      return { ok: false, message: `Dövüşçü kayıt hatası: ${insErr?.message ?? 'bilinmeyen'}` };
    }
    remoteFighterId = insData.id;
  }

  const { error: careerErr } = await supabase.from('career_states').upsert(
    {
      fighter_id: remoteFighterId,
      coach_id: user.id,
      current_org_tier: career.currentOrgTier,
      league_reputation: career.leagueReputation,
      current_rank: career.currentRank,
      holds_belt: career.holdsBelt,
      consecutive_losses: career.consecutiveLosses,
      relegation_count: career.relegationCount,
      career_day: career.careerDay,
      wins: career.wins,
      losses: career.losses,
      ko_wins: career.koWins,
      sub_wins: career.subWins,
      defeated_opponent_ids: career.defeatedOpponentIds as unknown as Json,
    },
    { onConflict: 'fighter_id' }
  );

  if (careerErr) {
    return { ok: false, message: `Kariyer senkronizasyon hatası: ${careerErr.message}` };
  }

  return {
    ok: true,
    message: `Dövüşçü ve kariyer durumu canlı Supabase bulutuna kaydedildi!`,
  };
}

export interface ServerValidationResponse {
  valid: boolean;
  serverVerified: boolean;
  powerRating: number;
  weightClass: string;
  warnings: string[];
}

export async function verifyFighterWithGoServer(
  fighter: FighterProfile
): Promise<ServerValidationResponse | null> {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 1800);
    const res = await fetch(`${GO_SERVER_URL}/api/validate-build`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: fighter.name,
        heightCm: fighter.heightCm,
        weightKg: fighter.weightKg,
        musclePct: fighter.musclePct,
        bodyFatPct: fighter.bodyFatPct,
        restPct: fighter.restPct,
        skillCount: fighter.unlockedSkills.length,
        stats: fighter.stats,
      }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (!res.ok) return null;
    return (await res.json()) as ServerValidationResponse;
  } catch {
    return null;
  }
}

const STORAGE_KEY = 'dfc_iron_corner_save_v1';

export function saveGameLocal(fighter: FighterProfile, career: CareerState): void {
  try {
    const payload = JSON.stringify({ fighter, career, savedAt: new Date().toISOString() });
    localStorage.setItem(STORAGE_KEY, payload);
  } catch {
    // ignore quota errors
  }
}

export function loadGameLocal(): { fighter: FighterProfile; career: CareerState } | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { fighter?: FighterProfile; career?: CareerState };
    if (!parsed.fighter || !parsed.career || typeof parsed.fighter.heightCm !== 'number') {
      return null;
    }
    const hydratedFighter: FighterProfile = {
      ...parsed.fighter,
      injuries: parsed.fighter.injuries ?? [],
      ageYears: parsed.fighter.ageYears ?? 24,
      cosmetics: {
        ...parsed.fighter.cosmetics,
        faceStyle: parsed.fighter.cosmetics?.faceStyle ?? 'classic_athletic',
      },
    };
    const hydratedCareer: CareerState = {
      ...parsed.career,
      campFunds: parsed.career.campFunds ?? 1200,
      sessionsSinceLastFight: parsed.career.sessionsSinceLastFight ?? 0,
      consecutiveRestSessions: parsed.career.consecutiveRestSessions ?? 0,
      daysSinceLastFight: parsed.career.daysSinceLastFight ?? 0,
    };
    return { fighter: hydratedFighter, career: hydratedCareer };
  } catch {
    return null;
  }
}

export function clearGameLocal(): void {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // ignore
  }
}
