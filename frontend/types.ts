export enum UserRole {
  PATIENT = 'PATIENT',
  DOCTOR = 'DOCTOR'
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  avatarUrl?: string;
}

export interface Report {
  id: string;
  date: string;
  imageUrl: string;
  status: 'Processing' | 'Completed' | 'Failed';
  summary?: string;
  findings?: string[];
  confidence?: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'model';
  text: string;
  timestamp: Date;
  isThinking?: boolean;
}

export interface AnalysisResponse {
  summary: string;
  findings: string[];
  recommendations: string[];
  disclaimer: string;
}

// Routes enum for navigation
export enum AppRoute {
  LANDING = '/',
  LOGIN = '/login',
  REGISTER = '/register',
  DASHBOARD = '/dashboard',
  ANALYSIS = '/analysis',
  PROFILE = '/profile',
}