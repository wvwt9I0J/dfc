export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[];

export type Database = {
  __InternalSupabase: {
    PostgrestVersion: '17.1';
  };
  public: {
    Tables: {
      career_states: {
        Row: {
          career_day: number;
          coach_id: string;
          consecutive_losses: number;
          current_org_tier: number;
          current_rank: number;
          defeated_opponent_ids: Json;
          fighter_id: number;
          holds_belt: boolean;
          id: number;
          ko_wins: number;
          league_reputation: number;
          losses: number;
          relegation_count: number;
          sub_wins: number;
          updated_at: string;
          wins: number;
        };
        Insert: {
          career_day?: number;
          coach_id: string;
          consecutive_losses?: number;
          current_org_tier?: number;
          current_rank?: number;
          defeated_opponent_ids?: Json;
          fighter_id: number;
          holds_belt?: boolean;
          id?: never;
          ko_wins?: number;
          league_reputation?: number;
          losses?: number;
          relegation_count?: number;
          sub_wins?: number;
          updated_at?: string;
          wins?: number;
        };
        Update: {
          career_day?: number;
          coach_id?: string;
          consecutive_losses?: number;
          current_org_tier?: number;
          current_rank?: number;
          defeated_opponent_ids?: Json;
          fighter_id?: number;
          holds_belt?: boolean;
          id?: never;
          ko_wins?: number;
          league_reputation?: number;
          losses?: number;
          relegation_count?: number;
          sub_wins?: number;
          updated_at?: string;
          wins?: number;
        };
        Relationships: [];
      };
      coach_profiles: {
        Row: {
          created_at: string;
          elo_rating: number;
          github_handle: string;
          id: string;
          online_losses: number;
          online_wins: number;
          updated_at: string;
          username: string;
        };
        Insert: {
          created_at?: string;
          elo_rating?: number;
          github_handle?: string;
          id: string;
          online_losses?: number;
          online_wins?: number;
          updated_at?: string;
          username: string;
        };
        Update: {
          created_at?: string;
          elo_rating?: number;
          github_handle?: string;
          id?: string;
          online_losses?: number;
          online_wins?: number;
          updated_at?: string;
          username?: string;
        };
        Relationships: [];
      };
      fighters: {
        Row: {
          active_diet: string;
          body_fat_pct: number;
          cns_fatigue: number;
          coach_id: string;
          cosmetics: Json;
          created_at: string;
          height_cm: number;
          id: number;
          muscle_pct: number;
          name: string;
          natural_weight_kg: number;
          nickname: string;
          reach_cm: number;
          rest_pct: number;
          skill_mastery_xp: number;
          skill_points: number;
          stance: string;
          stats: Json;
          unlocked_skills: Json;
          updated_at: string;
          weight_kg: number;
        };
        Insert: {
          active_diet?: string;
          body_fat_pct?: number;
          cns_fatigue?: number;
          coach_id: string;
          cosmetics?: Json;
          created_at?: string;
          height_cm: number;
          id?: never;
          muscle_pct?: number;
          name: string;
          natural_weight_kg: number;
          nickname?: string;
          reach_cm: number;
          rest_pct?: number;
          skill_mastery_xp?: number;
          skill_points?: number;
          stance?: string;
          stats?: Json;
          unlocked_skills?: Json;
          updated_at?: string;
          weight_kg: number;
        };
        Update: {
          active_diet?: string;
          body_fat_pct?: number;
          cns_fatigue?: number;
          coach_id?: string;
          cosmetics?: Json;
          created_at?: string;
          height_cm?: number;
          id?: never;
          muscle_pct?: number;
          name?: string;
          natural_weight_kg?: number;
          nickname?: string;
          reach_cm?: number;
          rest_pct?: number;
          skill_mastery_xp?: number;
          skill_points?: number;
          stance?: string;
          stats?: Json;
          unlocked_skills?: Json;
          updated_at?: string;
          weight_kg?: number;
        };
        Relationships: [];
      };
      match_history: {
        Row: {
          belt_change: string;
          coach_id: string;
          created_at: string;
          earned_sp: number;
          fighter_id: number;
          finish_round: number;
          id: number;
          method: string;
          mode: string;
          opponent_name: string;
          org_tier: number;
          relegated: boolean;
          reputation_delta: number;
          result: string;
          time_formatted: string;
        };
        Insert: {
          belt_change?: string;
          coach_id: string;
          created_at?: string;
          earned_sp?: number;
          fighter_id: number;
          finish_round: number;
          id?: never;
          method: string;
          mode: string;
          opponent_name: string;
          org_tier: number;
          relegated?: boolean;
          reputation_delta?: number;
          result: string;
          time_formatted?: string;
        };
        Update: {
          belt_change?: string;
          coach_id?: string;
          created_at?: string;
          earned_sp?: number;
          fighter_id?: number;
          finish_round?: number;
          id?: never;
          method?: string;
          mode?: string;
          opponent_name?: string;
          org_tier?: number;
          relegated?: boolean;
          reputation_delta?: number;
          result?: string;
          time_formatted?: string;
        };
        Relationships: [];
      };
      online_arena_rivals: {
        Row: {
          body_fat_pct: number;
          coach_counter_tip: string;
          coach_handle: string;
          cosmetics: Json;
          created_at: string;
          elo_rating: number;
          fighter_name: string;
          height_cm: number;
          id: number;
          losses: number;
          muscle_pct: number;
          nickname: string;
          scout_report: string;
          stance: string;
          stats: Json;
          unlocked_skills: Json;
          weight_class: string;
          weight_kg: number;
          wins: number;
        };
        Insert: {
          body_fat_pct?: number;
          coach_counter_tip?: string;
          coach_handle: string;
          cosmetics?: Json;
          created_at?: string;
          elo_rating: number;
          fighter_name: string;
          height_cm: number;
          id?: never;
          losses?: number;
          muscle_pct?: number;
          nickname: string;
          scout_report?: string;
          stance?: string;
          stats?: Json;
          unlocked_skills?: Json;
          weight_class: string;
          weight_kg: number;
          wins?: number;
        };
        Update: {
          body_fat_pct?: number;
          coach_counter_tip?: string;
          coach_handle?: string;
          cosmetics?: Json;
          created_at?: string;
          elo_rating?: number;
          fighter_name?: string;
          height_cm?: number;
          id?: never;
          losses?: number;
          muscle_pct?: number;
          nickname?: string;
          scout_report?: string;
          stance?: string;
          stats?: Json;
          unlocked_skills?: Json;
          weight_class?: string;
          weight_kg?: number;
          wins?: number;
        };
        Relationships: [];
      };
      organizations_catalog: {
        Row: {
          arena_theme: string;
          code: string;
          created_at: string;
          difficulty_label: string;
          min_recommended_power: number;
          name_tr: string;
          tier: number;
        };
        Insert: {
          arena_theme: string;
          code: string;
          created_at?: string;
          difficulty_label: string;
          min_recommended_power: number;
          name_tr: string;
          tier: number;
        };
        Update: {
          arena_theme?: string;
          code?: string;
          created_at?: string;
          difficulty_label?: string;
          min_recommended_power?: number;
          name_tr?: string;
          tier?: number;
        };
        Relationships: [];
      };
    };
    Views: {
      [_ in never]: never;
    };
    Functions: {
      [_ in never]: never;
    };
    Enums: {
      [_ in never]: never;
    };
    CompositeTypes: {
      [_ in never]: never;
    };
  };
};
