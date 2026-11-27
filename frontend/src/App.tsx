import { useState, useEffect, useCallback } from 'react';
import { LanguageProvider } from './context/LanguageContext';
import { Header } from './components/Header';
import { Dashboard } from './components/Dashboard';
import { checkBackendHealth } from './services/api';
import { HealthStatus } from './types';

export function App() {
  const [health, setHealth] = useState<HealthStatus>({
    status: 'loading',
    database: 'checking',
    app_name: 'Dukan Shati',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
  });

  const refreshHealth = useCallback(async () => {
    const status = await checkBackendHealth();
    setHealth(status);
  }, []);

  useEffect(() => {
    refreshHealth();
    // Periodically verify connection
    const interval = setInterval(refreshHealth, 15000);
    return () => clearInterval(interval);
  }, [refreshHealth]);

  return (
    <LanguageProvider>
      <div className="min-h-screen bg-slate-50 flex flex-col justify-between">
        <div>
          <Header health={health} />
          <main>
            <Dashboard health={health} onRefreshHealth={refreshHealth} />
          </main>
        </div>

        {/* Footer */}
        <footer className="mt-10 border-t border-slate-200/80 bg-white py-4 px-4 text-center text-xs text-slate-500">
          <p className="font-medium text-slate-700">
            దుకాణ్ సాథీ (Dukan Shati) &copy; 2026 – Mobile-First Kirana Bookkeeping
          </p>
          <p className="text-[11px] text-slate-400 mt-1">
            Built with React, TypeScript, Tailwind CSS, FastAPI, and SQLite (Integer Paise Architecture)
          </p>
        </footer>
      </div>
    </LanguageProvider>
  );
}

export default App;
