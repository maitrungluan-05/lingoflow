/**
 * LingoFlow — Auth Types
 */

export interface User {
  id: string;
  email: string;
  displayName: string;
  avatarUrl: string | null;
  isAdmin: boolean;
  isActive: boolean;
  emailVerifiedAt: string | null;
  profile: UserProfile | null;
  subscription: UserSubscription | null;
  createdAt: string;
}

export interface UserProfile {
  targetLanguage: LanguageCode;
  proficiencyLevel: ProficiencyLevel;
  learningGoal: string | null;
  dailyGoalMinutes: number;
}

export interface UserSubscription {
  tier: SubscriptionTier;
  status: SubscriptionStatus;
  currentPeriodEnd: string | null;
}

export type LanguageCode = "en" | "zh" | "ja" | "ko" | "de" | "fr" | "es";

export type ProficiencyLevel =
  | "beginner"
  | "elementary"
  | "intermediate"
  | "upper_intermediate"
  | "advanced";

export type SubscriptionTier = "free" | "pro" | "enterprise";

export type SubscriptionStatus =
  | "active"
  | "cancelled"
  | "past_due"
  | "trialing";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  displayName: string;
  nativeLanguage: LanguageCode;
  targetLanguage: LanguageCode;
  proficiencyLevel: ProficiencyLevel;
  timezone: string;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken?: string;    // May be set as cookie instead
  tokenType: "bearer";
  expiresIn: number;
  user: User;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}
