import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Activity,
  FileText,
  MessageSquare,
  HeartPulse,
  ShieldCheck,
  CheckCircle2,
} from 'lucide-react';
import { AppRoute } from '../src/types';
import { Button } from '../components/ui/UIComponents';

import anupPhoto from '../src/assets/team/anup.jpg';
import anuragPhoto from '../src/assets/team/anurag.jpg';
import anujayaPhoto from '../src/assets/team/anujaya.jpg';
import aayushaPhoto from '../src/assets/team/aayusha.jpg';

const serviceBlocks = [
  {
    title: 'AI Report Summarizer',
    description:
      'Converts technical report text into patient-friendly language while preserving medical context.',
    icon: FileText,
  },
  {
    title: 'X-Ray Analysis',
    description:
      'Uploads and analyzes lung X-rays to produce structured findings and recommendation-ready summaries.',
    icon: Activity,
  },
  {
    title: 'Clinical Q&A',
    description:
      'Ask follow-up questions against your report and receive contextual AI responses with clear guidance.',
    icon: MessageSquare,
  },
  {
    title: 'Care Coordination Signals',
    description:
      'Highlights next-step priorities and urgent follow-up prompts for safer decision-making.',
    icon: HeartPulse,
  },
];

const teamMembers = [
  { name: 'Anup Subedi', role: 'Frontend Development', photo: anupPhoto },
  { name: 'Anurag Singh', role: 'AI / Machine Learning', photo: anuragPhoto },
  { name: 'Anujaya Bhatarai', role: 'Backend Engineering & System Design', photo: anujayaPhoto },
  { name: 'Aayusha Shrestha', role: 'Documentation & User Support', photo: aayushaPhoto },
];

export const Landing: React.FC = () => {
  return (
    <div className="relative overflow-hidden">
      <section className="border-b border-[var(--mh-border)] bg-[#f6f8f5]">
        <div className="mx-auto grid w-[90%]  gap-10 px-4 py-14 sm:px-6 lg:grid-cols-2 lg:items-center lg:gap-12 lg:px-8 lg:py-20">
          <div>
            <span className="inline-flex items-center rounded-full bg-[var(--mh-primary-soft)] px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--mh-primary-deep)]">
              Trusted Digital Health Assistant
            </span>
            <h1 className="mt-5 text-left text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
              Healthcare insights,{' '}
              <span className="text-[var(--mh-primary)]">enhanced by AI</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              MedHelp helps you upload lung X-ray reports, review structured findings, and ask focused follow-up
              questions in one secure workspace.
            </p>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              <Link to={AppRoute.REGISTER}>
                <Button className="w-full px-6 py-3 sm:w-auto">
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to={AppRoute.LOGIN}>
                <Button variant="outline" className="w-full px-6 py-3 sm:w-auto">
                  Sign In
                </Button>
              </Link>
            </div>

            <p className="mt-4 text-xs text-slate-500">
              For informational support only. MedHelp is not a substitute for licensed medical diagnosis.
            </p>
          </div>

          <div className="rounded-2xl border border-[var(--mh-border)] bg-white p-5 shadow-sm sm:p-8">
            <h2 className="text-xl font-semibold text-slate-900">How MedHelp works</h2>
            <p className="mt-2 text-sm text-slate-600">
              Simple workflow inspired by the reference product structure, adapted to your current app flow.
            </p>

            <div className="mt-6 space-y-4">
              {[
                'Upload a PDF or image-based lung X-ray report.',
                'Generate AI findings and recommendations.',
                'Use the report-aware chat to ask targeted questions.',
              ].map((step) => (
                <div key={step} className="flex items-start gap-3">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 flex-shrink-0 text-[var(--mh-primary)]" />
                  <p className="text-sm text-slate-700">{step}</p>
                </div>
              ))}
            </div>

            <div className="mt-6 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
              <div className="flex items-start gap-2">
                <ShieldCheck className="mt-0.5 h-4 w-4 flex-shrink-0" />
                <p>Privacy-first approach with clear status visibility from upload through analysis completion.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6 lg:px-8 lg:py-16">
        <div className="mb-8 max-w-2xl">
          <p className="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--mh-primary)]">Core Services</p>
          <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">Focused clinical information blocks</h2>
          <p className="mt-3 text-slate-600">
            Borrowed from the reference service-card direction and tuned for a calmer, professional medical UI.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {serviceBlocks.map((service) => (
            <article
              key={service.title}
              className="rounded-2xl border border-[var(--mh-border)] bg-white p-5 shadow-sm transition-colors duration-200 hover:border-[var(--mh-primary)]"
            >
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--mh-primary-soft)]">
                <service.icon className="h-5 w-5 text-[var(--mh-primary-deep)]" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-slate-900">{service.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{service.description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="border-y border-[var(--mh-border)] bg-white">
        <div className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="mb-8">
            <p className="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--mh-primary)]">Behind MedHelp</p>
            <h2 className="mt-1 text-3xl font-bold tracking-tight text-slate-900">Team</h2>
          </div>

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {teamMembers.map((member) => (
              <article key={member.name} className="rounded-2xl border border-[var(--mh-border)] bg-[var(--mh-surface)] p-5 shadow-sm">
                <div className="mx-auto h-24 w-24 overflow-hidden rounded-full bg-slate-100">
                  <img src={member.photo} alt={member.name} className="h-full w-full object-cover" />
                </div>
                <h3 className="mt-4 text-center text-lg font-semibold text-slate-900">{member.name}</h3>
                <p className="text-center text-sm text-slate-600">{member.role}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-6 text-center sm:p-8">
          <h2 className="text-2xl font-bold text-slate-900">Ready to review your next report with confidence?</h2>
          <p className="mx-auto mt-3 max-w-2xl text-slate-600">
            Create an account to start secure uploads, guided analysis, and contextual report Q&A.
          </p>
          <div className="mt-6">
            <Link to={AppRoute.REGISTER}>
              <Button className="px-6 py-3">Create Free Account</Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};
