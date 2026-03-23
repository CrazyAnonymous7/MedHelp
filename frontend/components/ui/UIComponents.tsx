import React, { ButtonHTMLAttributes, InputHTMLAttributes } from 'react';

// --- BUTTON ---
interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger';
  isLoading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  isLoading,
  className = '',
  disabled,
  ...props
}) => {
  const baseStyles =
    'inline-flex items-center justify-center gap-2 px-4 py-2.5 border text-sm font-medium rounded-xl shadow-sm transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed active:scale-[0.99]';

  const variants = {
    primary:
      'border-transparent text-white bg-[var(--mh-primary)] hover:bg-[var(--mh-primary-deep)] focus:ring-emerald-200',
    secondary:
      'border-transparent text-[var(--mh-primary-deep)] bg-[var(--mh-primary-soft)] hover:bg-[#cbe8d8] focus:ring-emerald-200',
    outline:
      'border-[var(--mh-border)] text-slate-700 bg-white hover:bg-slate-50 focus:ring-emerald-100',
    danger:
      'border-transparent text-white bg-red-600 hover:bg-red-700 focus:ring-red-200',
  } as const;

  return (
    <button
      className={`${baseStyles} ${variants[variant]} ${className}`}
      disabled={isLoading || disabled}
      {...props}
    >
      {isLoading ? (
        <svg
          className="h-4 w-4 animate-spin"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
          ></path>
        </svg>
      ) : null}
      {children}
    </button>
  );
};

// --- INPUT ---
interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input: React.FC<InputProps> = ({ label, error, className = '', id, ...props }) => {
  return (
    <div className="w-full">
      {label && (
        <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-slate-700">
          {label}
        </label>
      )}
      <input
        id={id}
        className={`block w-full rounded-xl border bg-white px-3 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 shadow-sm transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-emerald-100 ${
          error
            ? 'border-red-300 focus:border-red-400'
            : 'border-[var(--mh-border)] focus:border-[var(--mh-primary)]'
        } ${className}`}
        {...props}
      />
      {error && <p className="mt-1.5 text-sm text-red-600">{error}</p>}
    </div>
  );
};

// --- CARD ---
export const Card: React.FC<{ children: React.ReactNode; className?: string; title?: string }> = ({
  children,
  className = '',
  title,
}) => (
  <div className={`overflow-hidden rounded-2xl border border-[var(--mh-border)] bg-[var(--mh-surface)] shadow-sm ${className}`}>
    {title && (
      <div className="border-b border-[var(--mh-border)] bg-[var(--mh-surface-soft)] px-5 py-4">
        <h3 className="text-lg font-semibold text-slate-900">{title}</h3>
      </div>
    )}
    <div className="px-5 py-5 sm:px-6">{children}</div>
  </div>
);

// --- BADGE ---
export const Badge: React.FC<{ children: React.ReactNode; type?: 'success' | 'warning' | 'error' | 'neutral' }> = ({
  children,
  type = 'neutral',
}) => {
  const styles = {
    success: 'bg-emerald-100 text-emerald-800',
    warning: 'bg-amber-100 text-amber-800',
    error: 'bg-red-100 text-red-800',
    neutral: 'bg-slate-100 text-slate-700',
  };

  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ${styles[type]}`}>
      {children}
    </span>
  );
};
