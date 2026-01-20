import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { User } from '../types';
import { api } from '../services/api';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  login: (email: string, pass: string) => Promise<void>;
  register: (data: any) => Promise<void>;
  logout: () => void;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Check local storage for token on mount
    const token = localStorage.getItem('medhelp_token');
    if (token) {
      // In a real app, validate token with backend here
      // For demo, we just restore the mock user
      setUser({
        id: '1',
        name: 'Alex Johnson',
        email: 'alex@example.com',
        role: 'PATIENT' as any
      });
    }
    setIsLoading(false);
  }, []);

  const login = async (email: string, pass: string) => {
    const response = await api.auth.login(email, pass);
    localStorage.setItem('medhelp_token', response.token);
    setUser(response.user);
  };

  const register = async (data: any) => {
    const response = await api.auth.register(data);
    localStorage.setItem('medhelp_token', response.token);
    setUser(response.user);
  };

  const logout = () => {
    localStorage.removeItem('medhelp_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, login, register, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};