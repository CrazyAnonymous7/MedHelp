import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../src/context/AuthContext';
import { Menu, X, Activity, User, LogOut, FileText, Home } from 'lucide-react';
import { AppRoute } from '../src/types';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isAuthenticated, logout } = useAuth();
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate(AppRoute.LANDING);
  };

  const navLinks = [
    { name: 'Dashboard', path: AppRoute.DASHBOARD, icon: Home },
    { name: 'Analysis', path: AppRoute.ANALYSIS, icon: Activity },
    { name: 'Profile', path: AppRoute.PROFILE, icon: User },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Header */}
      <header className="bg-white shadow-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex">
              <Link to={isAuthenticated ? AppRoute.DASHBOARD : AppRoute.LANDING} className="flex-shrink-0 flex items-center">
                <Activity className="h-8 w-8 text-teal-600" />
                <span className="ml-2 text-xl font-bold text-gray-900 tracking-tight">MedHelp</span>
              </Link>
              <div className="hidden sm:ml-6 sm:flex sm:space-x-8">
                {isAuthenticated && navLinks.map((link) => (
                  <Link
                    key={link.name}
                    to={link.path}
                    className={`${location.pathname === link.path
                      ? 'border-teal-500 text-gray-900'
                      : 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700'
                      } inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium`}
                  >
                    <link.icon className="w-4 h-4 mr-2" />
                    {link.name}
                  </Link>
                ))}
              </div>
            </div>
            <div className="hidden sm:ml-6 sm:flex sm:items-center">
              {isAuthenticated ? (
                <div className="flex items-center space-x-4">
                  <span className="text-sm text-gray-700">Hello, <strong>{user?.name}</strong></span>
                  <button
                    onClick={handleLogout}
                    className="p-1 rounded-full text-gray-400 hover:text-gray-500 focus:outline-none"
                    title="Logout"
                  >
                    <LogOut className="h-6 w-6" />
                  </button>
                </div>
              ) : (
                <div className="flex space-x-4">
                  <Link to={AppRoute.LOGIN} className="text-gray-500 hover:text-gray-900 px-3 py-2 rounded-md text-sm font-medium">Log in</Link>
                  <Link to={AppRoute.REGISTER} className="bg-teal-600 text-white hover:bg-teal-700 px-3 py-2 rounded-md text-sm font-medium">Sign up</Link>
                </div>
              )}
            </div>
            <div className="-mr-2 flex items-center sm:hidden">
              <button
                onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
                className="inline-flex items-center justify-center p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100 focus:outline-none"
              >
                {isMobileMenuOpen ? <X className="block h-6 w-6" /> : <Menu className="block h-6 w-6" />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Menu */}
        {isMobileMenuOpen && (
          <div className="sm:hidden bg-white border-t border-gray-200">
            <div className="pt-2 pb-3 space-y-1">
              {isAuthenticated ? (
                <>
                  {navLinks.map((link) => (
                    <Link
                      key={link.name}
                      to={link.path}
                      onClick={() => setIsMobileMenuOpen(false)}
                      className={`${location.pathname === link.path
                        ? 'bg-teal-50 border-teal-500 text-teal-700'
                        : 'border-transparent text-gray-500 hover:bg-gray-50 hover:border-gray-300 hover:text-gray-700'
                        } block pl-3 pr-4 py-2 border-l-4 text-base font-medium`}
                    >
                      <div className="flex items-center">
                        <link.icon className="w-5 h-5 mr-3" />
                        {link.name}
                      </div>
                    </Link>
                  ))}
                  <button
                    onClick={() => { handleLogout(); setIsMobileMenuOpen(false); }}
                    className="w-full text-left border-transparent text-gray-500 hover:bg-gray-50 hover:border-gray-300 hover:text-gray-700 block pl-3 pr-4 py-2 border-l-4 text-base font-medium"
                  >
                    <div className="flex items-center">
                      <LogOut className="w-5 h-5 mr-3" />
                      Logout
                    </div>
                  </button>
                </>
              ) : (
                <>
                  <Link to={AppRoute.LOGIN} onClick={() => setIsMobileMenuOpen(false)} className="block pl-3 pr-4 py-2 border-l-4 border-transparent text-base font-medium text-gray-500 hover:bg-gray-50 hover:text-gray-800">Log in</Link>
                  <Link to={AppRoute.REGISTER} onClick={() => setIsMobileMenuOpen(false)} className="block pl-3 pr-4 py-2 border-l-4 border-transparent text-base font-medium text-teal-600 hover:bg-gray-50 hover:text-teal-800">Sign up</Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-grow">
        {children}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200">
        <div className="max-w-7xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
          <div className="md:flex md:items-center md:justify-between">
            <div className="flex justify-center space-x-6 md:order-2">
              <a href="#" className="text-gray-400 hover:text-gray-500"><span className="sr-only">About</span>About</a>
              <a href="#" className="text-gray-400 hover:text-gray-500"><span className="sr-only">Privacy</span>Privacy</a>
              <a href="#" className="text-gray-400 hover:text-gray-500"><span className="sr-only">Terms</span>Terms</a>
              <a href="#" className="text-gray-400 hover:text-gray-500"><span className="sr-only">Contact</span>Contact</a>
            </div>
            <div className="mt-8 md:mt-0 md:order-1">
              <p className="text-center text-base text-gray-400">&copy; 2026 MedHelp AI. All rights reserved.</p>
              <p className="text-center text-xs text-gray-300 mt-2">MedHelp is a demonstration tool and does not provide medical advice.</p>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};