import { Report, User, UserRole } from '../types';

// Mock delay to simulate network latency
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

// Mock Data
const MOCK_USER: User = {
  id: '1',
  name: 'Alex Johnson',
  email: 'alex@example.com',
  role: UserRole.PATIENT,
};

const MOCK_REPORTS: Report[] = [
  {
    id: 'R-1023',
    date: '2023-10-15',
    imageUrl: 'https://picsum.photos/800/600?grayscale',
    status: 'Completed',
    summary: 'Clear lung fields. Normal cardiac silhouette.',
    confidence: 0.98,
  },
  {
    id: 'R-0912',
    date: '2023-09-01',
    imageUrl: 'https://picsum.photos/800/600?grayscale&blur=1',
    status: 'Completed',
    summary: 'Minor opacity in lower right lobe. Recommended follow-up.',
    confidence: 0.89,
  }
];

export const api = {
  auth: {
    login: async (email: string, password: string): Promise<{ user: User; token: string }> => {
      await delay(1000);
      if (email === 'fail@test.com') throw new Error('Invalid credentials');
      return { user: MOCK_USER, token: 'mock-jwt-token-123' };
    },
    register: async (data: any): Promise<{ user: User; token: string }> => {
      await delay(1500);
      return { user: MOCK_USER, token: 'mock-jwt-token-123' };
    },
    logout: async () => {
      await delay(500);
    }
  },
  reports: {
    list: async (): Promise<Report[]> => {
      await delay(800);
      return MOCK_REPORTS;
    },
    upload: async (file: File): Promise<Report> => {
      await delay(3000); // Simulate upload and initial processing
      return {
        id: `R-${Math.floor(Math.random() * 10000)}`,
        date: new Date().toISOString().split('T')[0],
        imageUrl: URL.createObjectURL(file),
        status: 'Completed',
        summary: 'No acute cardiopulmonary abnormality. Lungs are clear.',
        findings: ['Lungs clear', 'Normal heart size', 'No pleural effusion'],
        confidence: 0.95
      };
    }
  }
};