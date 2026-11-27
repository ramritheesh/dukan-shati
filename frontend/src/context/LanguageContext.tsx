import React, { createContext, useContext, useState } from 'react';
import { Language } from '../types';
import { UI_STRINGS } from '../utils/formatters';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  toggleLanguage: () => void;
  strings: typeof UI_STRINGS.te;
}

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguage] = useState<Language>('te');

  const toggleLanguage = () => {
    setLanguage(prev => (prev === 'te' ? 'en' : 'te'));
  };

  const strings = UI_STRINGS[language];

  return (
    <LanguageContext.Provider value={{ language, setLanguage, toggleLanguage, strings }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return context;
};
