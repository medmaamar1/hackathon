'use client';

import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  ArrowUpRight, 
  ArrowDownRight, 
  DollarSign, 
  CreditCard,
  Briefcase,
  Sparkles
} from 'lucide-react';
import styles from '../components/dashboard/Dashboard.module.css';

const transactions = [
  { id: 1, name: 'Apple Store', date: 'Oct 12, 2023', amount: -999.00, status: 'Completed', icon: '' },
  { id: 2, name: 'Grocery Market', date: 'Oct 11, 2023', amount: -124.50, status: 'Completed', icon: '🛒' },
  { id: 3, name: 'Monthly Salary', date: 'Oct 10, 2023', amount: 4500.00, status: 'Completed', icon: '💰' },
  { id: 4, name: 'Netflix Subscription', date: 'Oct 08, 2023', amount: -15.99, status: 'Pending', icon: '📺' },
  { id: 5, name: 'Amazon Web Services', date: 'Oct 05, 2023', amount: -42.00, status: 'Completed', icon: '☁️' },
];

export default function Dashboard() {
  return (
    <div className={styles.dashboard}>
      <section className={styles.grid}>
        {/* Total Balance */}
        <div className={`${styles.card} glass glass-hover`}>
          <div className={styles.cardTitle}>
            <span>Total Balance</span>
            <DollarSign size={18} className="text-secondary" />
          </div>
          <div className={styles.value}>$54,230.00</div>
          <div className={`${styles.percentage} ${styles.positive}`}>
            <TrendingUp size={14} />
            <span>+12.5%</span>
          </div>
        </div>

        {/* Monthly Income */}
        <div className={`${styles.card} glass glass-hover`}>
          <div className={styles.cardTitle}>
            <span>Monthly Income</span>
            <ArrowUpRight size={18} style={{ color: '#22c55e' }} />
          </div>
          <div className={styles.value}>$8,400.00</div>
          <div className={`${styles.percentage} ${styles.positive}`}>
            <TrendingUp size={14} />
            <span>+4.2%</span>
          </div>
        </div>

        {/* Monthly Expenses */}
        <div className={`${styles.card} glass glass-hover`}>
          <div className={styles.cardTitle}>
            <span>Monthly Expenses</span>
            <ArrowDownRight size={18} style={{ color: '#ef4444' }} />
          </div>
          <div className={styles.value}>$3,210.00</div>
          <div className={`${styles.percentage} ${styles.negative}`}>
            <TrendingDown size={14} />
            <span>-2.1%</span>
          </div>
        </div>
      </section>

      <div className={styles.section}>
        {/* Recent Transactions */}
        <div className={`${styles.transactions} glass`}>
          <h2 className={styles.sectionTitle}>Recent Transactions</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {transactions.map((tx) => (
              <div 
                key={tx.id} 
                style={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  justifyContent: 'space-between',
                  padding: '12px',
                  borderRadius: 'var(--radius-md)',
                  background: 'rgba(255, 255, 255, 0.02)'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                  <div style={{ 
                    width: '40px', 
                    height: '40px', 
                    borderRadius: '10px', 
                    background: 'var(--bg-secondary)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '20px'
                  }}>
                    {tx.icon}
                  </div>
                  <div>
                    <div style={{ fontWeight: '600', fontSize: '15px' }}>{tx.name}</div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{tx.date}</div>
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ 
                    fontWeight: '700', 
                    fontSize: '15px',
                    color: tx.amount < 0 ? 'var(--text-primary)' : '#22c55e'
                  }}>
                    {tx.amount < 0 ? '-' : '+'}${Math.abs(tx.amount).toFixed(2)}
                  </div>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{tx.status}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* AI Insights Sidebar */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <div className={`${styles.aiInsight} glass`}>
            <div className={styles.insightHeader}>
              <Sparkles size={18} />
              <span>AI SMART ADVICE</span>
            </div>
            <p className={styles.insightText}>
              Your subscription to <strong>Netflix</strong> is increasing next month. Based on your current spending, you could save $190/year by switching to an annual plan.
            </p>
            <button style={{ 
              marginTop: '12px', 
              padding: '10px', 
              borderRadius: 'var(--radius-md)', 
              background: 'var(--accent-blue)', 
              color: 'white',
              fontSize: '13px',
              fontWeight: '600'
            }}>
              Optimize Now
            </button>
          </div>

          <div className={`${styles.aiInsight} glass`} style={{ borderColor: 'rgba(139, 92, 246, 0.2)' }}>
            <div className={styles.insightHeader} style={{ color: 'var(--accent-violet)' }}>
              <CreditCard size={18} />
              <span>CREDIT TIP</span>
            </div>
            <p className={styles.insightText}>
              Keep your utilization below 30% to improve your score by ~40 points this quarter.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
