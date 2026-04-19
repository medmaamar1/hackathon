'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { 
  LayoutDashboard, 
  FileText, 
  Wallet, 
  Clock, 
  Users, 
  Settings, 
  LogOut,
  Sparkles
} from 'lucide-react';
import styles from './Sidebar.module.css';


const mainNav = [
  { href: '/', icon: LayoutDashboard, label: 'Balance' },
  { href: '/cards', icon: Wallet, label: 'Cards' },
  { href: '/transactions', icon: Clock, label: 'Transactions' },
  { href: '/recipients', icon: Users, label: 'Recipients' },
];

const otherNav = [
  { href: '/integrations', icon: FileText, label: 'Integrations' },
  { href: '/settings', icon: Settings, label: 'Settings' },
  { href: '/help', icon: Sparkles, label: 'Get Help' },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className={styles.sidebar}>
      <div className={styles.logo}>
        <Sparkles className="text-gradient" size={28} />
        <span className="text-gradient">Horizon</span>
      </div>


      <nav className={styles.nav}>
        <div className={styles.navSection}>
          <span className={styles.sectionLabel}>MAIN</span>
          {mainNav.map((item) => {
            const isActive = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`${styles.navItem} ${isActive ? styles.active : ''}`}
              >
                <Icon size={20} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </div>
        <div className={styles.navSection}>
          <span className={styles.sectionLabel}>OTHER</span>
          {otherNav.map((item) => {
            const isActive = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`${styles.navItem} ${isActive ? styles.active : ''}`}
              >
                <Icon size={20} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>

      {/* Support Section */}
      <div className={styles.supportBox}>
        <div className={styles.supportText}>Need Support?</div>
        <div className={styles.supportSubtext}>Contact with one of our experts to get support.</div>
        <button className={styles.supportBtn}>Contact Us</button>
      </div>

      <div className={styles.footer}>
        <div className={styles.userProfile}>
          <div className={styles.avatar}></div>
          <div className={styles.userInfo}>
            <span className={styles.userName}>Alex John</span>
            <span className={styles.userRole}>john@email.com</span>
          </div>
          <LogOut size={18} className={styles.logoutIcon} style={{ marginLeft: 'auto', cursor: 'pointer', opacity: 0.6 }} />
        </div>
      </div>
    </aside>
  );
}
