import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getFeatures, getStats } from '../api';

function Home() {
  const [features, setFeatures] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [featuresRes, statsRes] = await Promise.all([
          getFeatures(),
          getStats()
        ]);
        setFeatures(featuresRes.data.features);
        setStats(statsRes.data);
      } catch (err) {
        console.error('Error fetching data:', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  return (
    <div>
      <h1 className="page-title">Fish Feature Search System</h1>

      <div className="card">
        <h2 className="card-title">Overview</h2>
        <p style={{ marginBottom: '1rem', color: 'var(--text-secondary)' }}>
          A system for fish image similarity search using various feature extraction methods.
        </p>

        {stats && (
          <div style={{ display: 'flex', gap: '2rem' }}>
            <div>
              <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--primary)' }}>
                {stats.total || 0}
              </div>
              <div style={{ color: 'var(--text-secondary)' }}>Total Features</div>
            </div>
            <div>
              <div style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--primary)' }}>
                {stats.feature_types?.length || 0}
              </div>
              <div style={{ color: 'var(--text-secondary)' }}>Feature Types</div>
            </div>
          </div>
        )}
      </div>

      <h2 className="card-title" style={{ marginTop: '2rem' }}>Available Features</h2>

      <div className="feature-grid">
        {features.map((feature) => (
          <Link
            key={feature.name}
            to={`/docs/${feature.name}`}
            className="feature-card"
          >
            <h3>{feature.name}</h3>
            <p>{feature.description}</p>
            <div style={{ marginTop: '1rem', display: 'flex', gap: '0.5rem' }}>
              <span className="badge badge-primary">
                {feature.dimension} dimensions
              </span>
              {stats?.counts?.[feature.name] && (
                <span className="badge badge-success">
                  {stats.counts[feature.name]} images
                </span>
              )}
            </div>
          </Link>
        ))}
      </div>

      <div className="card" style={{ marginTop: '2rem' }}>
        <h2 className="card-title">Quick Start</h2>
        <ol style={{ paddingLeft: '1.5rem', color: 'var(--text-secondary)' }}>
          <li style={{ marginBottom: '0.5rem' }}>
            Go to <Link to="/search" style={{ color: 'var(--primary)' }}>Search</Link> page
          </li>
          <li style={{ marginBottom: '0.5rem' }}>
            Upload a fish image
          </li>
          <li style={{ marginBottom: '0.5rem' }}>
            Select a feature type
          </li>
          <li>
            View similar images from the database
          </li>
        </ol>
      </div>
    </div>
  );
}

export default Home;
