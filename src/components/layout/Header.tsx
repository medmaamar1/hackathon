'use client';

import React from 'react';
import { Search, Bell, HelpCircle, Sparkles } from 'lucide-react';
import styles from './Header.module.css';

export default function Header() {
  return (
    <header className={styles.header}>
      <div className={styles.titleSection}>
        <h1 className={styles.title}>Welcome back, Alex</h1>
        <p className={styles.subtitle}>Here's what's happening with your accounts today.</p>
      </div>

      <div className={styles.actions}>
        <div className={styles.searchBox}>
          <Search size={18} />
          <input 
            type="text" 
            placeholder="Search transactions, docs..." 
            className={styles.searchInput} 
          />
        </div>

        <button className={styles.aiAssistant}>
          <Sparkles size={16} />
          <span>Ask AI Helper</span>
        </button>

        <button className={styles.iconButton}>
          <Bell size={20} />
        </button>

        <button className={styles.iconButton}>
          <HelpCircle size={20} />
        </button>
      </div>
    </header>
  );
}
