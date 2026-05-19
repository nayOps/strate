'use client';

import React, { useEffect, useState } from 'react';
import { DashboardStats } from '../../types';
import { apiService } from '../../services/api';

// Icônes simples en SVG
const UsersIcon = () => (
  <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
  </svg>
);

const TrendingUpIcon = () => (
  <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
  </svg>
);

const CheckCircleIcon = () => (
  <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);

const ServerIcon = () => (
  <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01" />
  </svg>
);

interface StatCardProps {
  title: string;
  value: string | number;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ReactNode;
  color: 'blue' | 'green' | 'yellow' | 'red';
}

const StatCard: React.FC<StatCardProps> = ({ title, value, change, changeType = 'neutral', icon, color }) => {
  const colorClasses = {
    blue: 'bg-secondary-50 text-secondary-600',
    green: 'bg-success-50 text-success-600',
    yellow: 'bg-accent-50 text-accent-600',
    red: 'bg-primary-50 text-primary-600',
  };

  const changeColorClasses = {
    positive: 'text-success-600',
    negative: 'text-error-600',
    neutral: 'text-gray-600',
  };

  return (
    <div className="bg-white rounded-lg shadow-soft p-6 hover:shadow-medium transition-shadow">
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-600 uppercase tracking-wide">{title}</p>
          <p className="mt-2 text-3xl font-bold text-gray-900">{value}</p>
          {change && (
            <p className={`mt-2 text-sm font-medium ${changeColorClasses[changeType]}`}>
              {change}
            </p>
          )}
        </div>
        <div className={`flex-shrink-0 ${colorClasses[color]} p-3 rounded-lg`}>
          {icon}
        </div>
      </div>
    </div>
  );
};

interface StrataBarProps {
  name: string;
  count: number;
  total: number;
  color: string;
}

const StrataBar: React.FC<StrataBarProps> = ({ name, count, total }) => {
  const percentage = total > 0 ? (count / total) * 100 : 0;
  
  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center text-sm">
        <span className="font-medium text-gray-700">{name}</span>
        <span className="text-gray-600">{count.toLocaleString()}</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2.5">
        <div
          className="bg-secondary-600 h-2.5 rounded-full transition-all duration-500"
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
};

const DashboardOverview: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  const fetchStats = async () => {
    try {
      const data = await apiService.getDashboardStats();
      setStats(data);
      setLastUpdate(new Date());
      setError(null);
    } catch (e: any) {
      setError(e.message || 'Erreur de chargement des statistiques');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
    // Rafraîchir toutes les 30 secondes
    const interval = setInterval(fetchStats, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-secondary-600"></div>
          <p className="mt-4 text-gray-600">Chargement des statistiques…</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-error-50 border border-error-200 rounded-lg p-6">
        <div className="flex items-center">
          <svg className="h-6 w-6 text-error-600 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div>
            <h3 className="text-sm font-medium text-error-800">Erreur de chargement</h3>
            <p className="text-sm text-error-700 mt-1">{error}</p>
          </div>
        </div>
        <button
          onClick={fetchStats}
          className="mt-4 px-4 py-2 bg-error-600 text-white text-sm font-medium rounded-md hover:bg-error-700"
        >
          Réessayer
        </button>
      </div>
    );
  }

  if (!stats) return null;

  const totalStrata = Object.values(stats.by_strata).reduce((acc: number, val) => acc + (val as number), 0);

  return (
    <div className="space-y-6">
      {/* En-tête avec dernière mise à jour */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Vue d'ensemble</h2>
          <p className="text-sm text-gray-600 mt-1">
            Dernière mise à jour : {lastUpdate.toLocaleTimeString('fr-FR')}
          </p>
        </div>
        <button
          onClick={fetchStats}
          className="px-4 py-2 bg-secondary-600 text-white text-sm font-medium rounded-md hover:bg-secondary-700 transition-colors"
        >
          Actualiser
        </button>
      </div>

      {/* Cartes de statistiques principales */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total enrôlés"
          value={stats.total_enrolled.toLocaleString()}
          change={stats.enrollments_this_month > 0 ? `+${stats.enrollments_this_month} ce mois` : 'Aucun enrôlement ce mois'}
          changeType={stats.enrollments_this_month > 0 ? 'positive' : 'neutral'}
          icon={<UsersIcon />}
          color="blue"
        />
        
        <StatCard
          title="Aujourd'hui"
          value={stats.enrollments_today.toLocaleString()}
          change={stats.enrollments_today > 0 ? 'En progression' : 'Aucun enrôlement'}
          changeType={stats.enrollments_today > 0 ? 'positive' : 'neutral'}
          icon={<TrendingUpIcon />}
          color="green"
        />
        
        <StatCard
          title="Qualité données"
          value={`${Math.round(stats.quality_score * 100)}%`}
          change={stats.quality_score >= 0.9 ? 'Excellente' : stats.quality_score >= 0.7 ? 'Bonne' : 'À améliorer'}
          changeType={stats.quality_score >= 0.9 ? 'positive' : stats.quality_score >= 0.7 ? 'neutral' : 'negative'}
          icon={<CheckCircleIcon />}
          color="yellow"
        />
        
        <StatCard
          title="Santé système"
          value={stats.system_health.status}
          change={`${Math.round(stats.system_health.response_time)} ms`}
          changeType={stats.system_health.response_time < 200 ? 'positive' : 'neutral'}
          icon={<ServerIcon />}
          color="red"
        />
      </div>

      {/* Graphiques et répartitions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Répartition par strate */}
        <div className="bg-white rounded-lg shadow-soft p-6">
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-lg font-semibold text-gray-900">Répartition par strate</h3>
            <span className="text-sm font-medium text-gray-600">
              {totalStrata} total
            </span>
          </div>
          
          {Object.keys(stats.by_strata).length > 0 ? (
            <div className="space-y-4">
              {Object.entries(stats.by_strata)
                .sort(([, a], [, b]) => (b as number) - (a as number))
                .slice(0, 8)
                .map(([name, count]) => (
                  <StrataBar
                    key={name}
                    name={name}
                    count={count as number}
                    total={totalStrata}
                    color="secondary"
                  />
                ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <p>Aucune donnée disponible</p>
              <p className="text-sm mt-2">Les statistiques apparaîtront après les premiers enrôlements</p>
            </div>
          )}
        </div>

        {/* Répartition par province */}
        <div className="bg-white rounded-lg shadow-soft p-6">
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-lg font-semibold text-gray-900">Répartition par province</h3>
            <span className="text-sm font-medium text-gray-600">
              {Object.keys(stats.by_province).length} provinces
            </span>
          </div>
          
          {Object.keys(stats.by_province).length > 0 ? (
            <div className="space-y-3">
              {Object.entries(stats.by_province)
                .sort(([, a], [, b]) => (b as number) - (a as number))
                .slice(0, 10)
                .map(([province, count]) => (
                  <div key={province} className="flex justify-between items-center py-2 border-b border-gray-100 last:border-0">
                    <span className="text-sm font-medium text-gray-700">{province}</span>
                    <span className="text-sm text-gray-900 font-semibold">{(count as number).toLocaleString()}</span>
                  </div>
                ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <p>Aucune donnée disponible</p>
              <p className="text-sm mt-2">Les statistiques apparaîtront après les premiers enrôlements</p>
            </div>
          )}
        </div>
      </div>

      {/* Informations système détaillées */}
      <div className="bg-white rounded-lg shadow-soft p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">État du système</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="flex items-center space-x-3">
            <div className={`h-3 w-3 rounded-full ${stats.system_health.status === 'HEALTHY' ? 'bg-success-500' : 'bg-error-500'} animate-pulse`}></div>
            <div>
              <p className="text-sm font-medium text-gray-700">Statut</p>
              <p className="text-lg font-semibold text-gray-900">{stats.system_health.status}</p>
            </div>
          </div>
          
          <div>
            <p className="text-sm font-medium text-gray-700">Temps de disponibilité</p>
            <p className="text-lg font-semibold text-gray-900">
              {Math.floor(stats.system_health.uptime / 86400)}j {Math.floor((stats.system_health.uptime % 86400) / 3600)}h
            </p>
          </div>
          
          <div>
            <p className="text-sm font-medium text-gray-700">Temps de réponse moyen</p>
            <p className="text-lg font-semibold text-gray-900">
              {stats.system_health.response_time} ms
            </p>
          </div>
        </div>
      </div>

      {/* Actions rapides */}
      <div className="bg-gradient-to-r from-secondary-50 to-primary-50 rounded-lg shadow-soft p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Actions rapides</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <a
            href="/enrollment"
            className="block p-4 bg-white rounded-lg hover:shadow-md transition-shadow text-center"
          >
            <div className="text-secondary-600 font-semibold mb-1">Nouvel enrôlement</div>
            <div className="text-sm text-gray-600">Enregistrer une nouvelle personne</div>
          </a>
          
          <button
            className="p-4 bg-white rounded-lg hover:shadow-md transition-shadow text-center"
            onClick={() => alert('Fonctionnalité à venir')}
          >
            <div className="text-secondary-600 font-semibold mb-1">Rechercher</div>
            <div className="text-sm text-gray-600">Rechercher dans le FGP</div>
          </button>
          
          <button
            className="p-4 bg-white rounded-lg hover:shadow-md transition-shadow text-center"
            onClick={() => alert('Fonctionnalité à venir')}
          >
            <div className="text-secondary-600 font-semibold mb-1">Rapports</div>
            <div className="text-sm text-gray-600">Générer des rapports</div>
          </button>
        </div>
      </div>
    </div>
  );
};

export default DashboardOverview;

