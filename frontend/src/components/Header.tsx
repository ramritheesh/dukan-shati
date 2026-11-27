import React from 'react';
import { Store, Languages, Wifi, WifiOff } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { HealthStatus } from '../types';

interface HeaderProps {
  health: HealthStatus;
}

export const Header: React.FC<HeaderProps> = ({ health }) => {
  const { language, toggleLanguage, strings } = useLanguage();

  return (
    <header className="sticky top-0 z-30 bg-amber-600 text-white shadow-md">
      <div className="max-w-4xl mx-auto px-4 py-3 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-2.5">
          <div className="bg-white/10 p-2 rounded-xl backdrop-blur-sm border border-white/20">
            <Store className="w-6 h-6 text-amber-100" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight">
                {language === 'te' ? 'దుకాణ్ సాథీ' : 'Dukan Shati'}
              </h1>
              <span className="text-[10px] font-semibold bg-amber-700/80 px-1.5 py-0.5 rounded border border-amber-500/50 text-amber-100">
                Kirana 1.0
              </span>
            </div>
            <p className="text-xs text-amber-100/90 hidden sm:block">
              {strings.tagline}
            </p>
          </div>
        </div>

        {/* Status Pill & Language Switcher */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Health indicator */}
          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
              health.status === 'ok'
                ? 'bg-emerald-500/20 text-emerald-100 border-emerald-400/30'
                : 'bg-rose-500/20 text-rose-100 border-rose-400/30'
            }`}
            title={`Database: ${health.database}`}
          >
            {health.status === 'ok' ? (
              <>
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                <Wifi className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{strings.connected}</span>
              </>
            ) : (
              <>
                <span className="w-2 h-2 rounded-full bg-rose-400" />
                <WifiOff className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{strings.disconnected}</span>
              </>
            )}
          </div>

          {/* Bilingual Switcher */}
          <button
            onClick={toggleLanguage}
            className="flex items-center gap-1.5 bg-amber-700 hover:bg-amber-800 active:scale-95 text-white px-3 py-1.5 rounded-lg text-xs font-semibold border border-amber-500/60 transition shadow-sm"
            aria-label="Toggle language between Telugu and English"
          >
            <Languages className="w-3.5 h-3.5" />
            <span>{language === 'te' ? 'తెలుగు / EN' : 'English / తె'}</span>
          </button>
        </div>
      </div>
    </header>
  );
};
