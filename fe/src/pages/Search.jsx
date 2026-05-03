import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { searchMultiFeature } from '../api';

function Search() {
  const [uploadedImage, setUploadedImage] = useState(null);
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [file, setFile] = useState(null);

  // Feature toggles
  const [useHistogram, setUseHistogram] = useState(true);
  const [useShape, setUseShape] = useState(true);
  const [useTexture, setUseTexture] = useState(true);
  const [useColorMoments, setUseColorMoments] = useState(false);
  const [useHog, setUseHog] = useState(false);

  // Weights
  const [weightHistogram, setWeightHistogram] = useState(35);
  const [weightShape, setWeightShape] = useState(25);
  const [weightTexture, setWeightTexture] = useState(20);
  const [weightColorMoments, setWeightColorMoments] = useState(10);
  const [weightHog, setWeightHog] = useState(10);

  const [topK, setTopK] = useState(10);

  const onDrop = useCallback((acceptedFiles) => {
    const f = acceptedFiles[0];
    if (!f) return;
    setFile(f);
    setUploadedImage(URL.createObjectURL(f));
    setResults(null);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.jpg', '.jpeg', '.png'] },
    multiple: false
  });

  const handleSearch = async () => {
    if (!file) return;
    if (!useHistogram && !useShape && !useTexture && !useColorMoments && !useHog) {
      alert('Vui lòng chọn ít nhất 1 loại đặc trưng');
      return;
    }

    setSearching(true);
    try {
      const res = await searchMultiFeature(file, {
        topK,
        useHistogram,
        useShape,
        useTexture,
        useColorMoments,
        useHog,
        weightHistogram: weightHistogram / 100,
        weightShape: weightShape / 100,
        weightTexture: weightTexture / 100,
        weightColorMoments: weightColorMoments / 100,
        weightHog: weightHog / 100
      });
      setResults(res.data);
    } catch (err) {
      console.error('Search error:', err);
      alert('Lỗi tìm kiếm. Kiểm tra backend đang chạy.');
    } finally {
      setSearching(false);
    }
  };

  const getScoreColor = (score) => {
    if (score >= 80) return '#22c55e';
    if (score >= 60) return '#f59e0b';
    return '#ef4444';
  };

  const featureLabels = {
    histogram: 'Màu sắc',
    shape: 'Hình dạng',
    texture: 'Kết cấu',
    color_moments: 'Color Moments',
    hog: 'HOG'
  };

  const features = [
    { key: 'histogram', name: 'Màu sắc (Histogram)', desc: 'RGB histogram 3 vùng', color: '#2563eb', use: useHistogram, setUse: setUseHistogram, weight: weightHistogram, setWeight: setWeightHistogram },
    { key: 'shape', name: 'Hình dạng (Shape)', desc: 'Hu Moments + Geometry', color: '#22c55e', use: useShape, setUse: setUseShape, weight: weightShape, setWeight: setWeightShape },
    { key: 'texture', name: 'Kết cấu (Texture)', desc: 'LBP + GLCM', color: '#f59e0b', use: useTexture, setUse: setUseTexture, weight: weightTexture, setWeight: setWeightTexture },
    { key: 'color_moments', name: 'Color Moments', desc: 'Mean, Std, Skewness', color: '#8b5cf6', use: useColorMoments, setUse: setUseColorMoments, weight: weightColorMoments, setWeight: setWeightColorMoments },
    { key: 'hog', name: 'HOG', desc: 'Gradient orientations', color: '#ec4899', use: useHog, setUse: setUseHog, weight: weightHog, setWeight: setWeightHog },
  ];

  return (
    <div>
      <h1 className="page-title">Tìm kiếm cá tương tự</h1>

      <div style={{ display: 'grid', gridTemplateColumns: '380px 1fr', gap: '1.5rem' }}>
        {/* Left Panel */}
        <div>
          {/* Upload */}
          <div className="card">
            <h3 className="card-title">Ảnh truy vấn</h3>
            <div
              {...getRootProps()}
              className={`dropzone ${isDragActive ? 'active' : ''}`}
              style={{ padding: '1.5rem' }}
            >
              <input {...getInputProps()} />
              {uploadedImage ? (
                <img
                  src={uploadedImage}
                  alt="Query"
                  style={{ maxWidth: '100%', maxHeight: '150px', borderRadius: '8px' }}
                />
              ) : (
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: '2.5rem', marginBottom: '0.5rem' }}>🐟</div>
                  <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
                    Kéo thả hoặc click để chọn ảnh
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Feature Selection */}
          <div className="card">
            <h3 className="card-title">Chọn đặc trưng ({features.filter(f => f.use).length}/5)</h3>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              {features.map(f => (
                <label
                  key={f.key}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    padding: '0.6rem 0.75rem',
                    background: f.use ? `${f.color}15` : 'var(--bg-secondary)',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    border: f.use ? `2px solid ${f.color}` : '2px solid transparent',
                    transition: 'all 0.2s'
                  }}
                >
                  <input
                    type="checkbox"
                    checked={f.use}
                    onChange={(e) => f.setUse(e.target.checked)}
                    style={{ marginRight: '0.6rem', width: '16px', height: '16px', accentColor: f.color }}
                  />
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{f.name}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{f.desc}</div>
                  </div>
                  {f.use && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                      <input
                        type="number"
                        value={f.weight}
                        onChange={(e) => f.setWeight(Math.max(0, Math.min(100, parseInt(e.target.value) || 0)))}
                        onClick={(e) => e.stopPropagation()}
                        style={{
                          width: '45px',
                          padding: '0.2rem',
                          borderRadius: '4px',
                          border: '1px solid var(--border)',
                          textAlign: 'center',
                          fontSize: '0.85rem'
                        }}
                      />
                      <span style={{ fontSize: '0.85rem' }}>%</span>
                    </div>
                  )}
                </label>
              ))}
            </div>

            <div style={{ marginTop: '1rem' }}>
              <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 500, fontSize: '0.9rem' }}>
                Số kết quả: {topK}
              </label>
              <input
                type="range"
                min="5"
                max="20"
                value={topK}
                onChange={(e) => setTopK(parseInt(e.target.value))}
                style={{ width: '100%' }}
              />
            </div>

            <button
              className="btn btn-primary"
              onClick={handleSearch}
              disabled={!file || searching}
              style={{ width: '100%', marginTop: '1rem', padding: '0.875rem', fontSize: '1rem' }}
            >
              {searching ? 'Đang tìm kiếm...' : '🔍 Tìm kiếm'}
            </button>
          </div>
        </div>

        {/* Right Panel - Results */}
        <div>
          {results ? (
            <div className="card">
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '1rem',
                flexWrap: 'wrap',
                gap: '0.5rem'
              }}>
                <div>
                  <h3 className="card-title" style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                    Kết quả ({results.total_results} ảnh)
                    {results.latency_ms && (
                      <span style={{ fontSize: '0.8rem', color: '#10b981', background: '#ecfdf5', padding: '2px 8px', borderRadius: '12px', fontWeight: 'normal' }}>
                        ⏱ {results.latency_ms} ms
                      </span>
                    )}
                  </h3>
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                  {results.features_used.map(f => featureLabels[f]).join(' + ')}
                </div>
              </div>

              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
                gap: '1rem'
              }}>
                {results.results.map((result, idx) => (
                  <div
                    key={idx}
                    style={{
                      background: 'var(--bg)',
                      border: '1px solid var(--border)',
                      borderRadius: '12px',
                      overflow: 'hidden',
                      transition: 'transform 0.2s, box-shadow 0.2s'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.transform = 'translateY(-2px)';
                      e.currentTarget.style.boxShadow = '0 4px 12px rgba(0,0,0,0.1)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.transform = 'none';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    {result.thumbnail && (
                      <img
                        src={`data:image/jpeg;base64,${result.thumbnail}`}
                        alt={result.filename}
                        style={{ width: '100%', height: '110px', objectFit: 'cover' }}
                      />
                    )}
                    <div style={{ padding: '0.6rem' }}>
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        marginBottom: '0.4rem'
                      }}>
                        <span style={{
                          fontSize: '1.3rem',
                          fontWeight: 700,
                          color: getScoreColor(result.similarity)
                        }}>
                          {result.similarity}%
                        </span>
                        <span style={{
                          background: getScoreColor(result.similarity),
                          color: 'white',
                          padding: '0.15rem 0.4rem',
                          borderRadius: '4px',
                          fontSize: '0.65rem',
                          fontWeight: 600
                        }}>
                          #{idx + 1}
                        </span>
                      </div>

                      <div style={{ fontSize: '0.7rem' }}>
                        {Object.entries(result.scores).map(([feature, score]) => (
                          <div
                            key={feature}
                            style={{
                              display: 'flex',
                              justifyContent: 'space-between',
                              padding: '0.1rem 0',
                              color: 'var(--text-secondary)'
                            }}
                          >
                            <span>{featureLabels[feature]}:</span>
                            <span style={{ fontWeight: 500 }}>{score}%</span>
                          </div>
                        ))}
                      </div>

                      <div style={{
                        marginTop: '0.4rem',
                        paddingTop: '0.4rem',
                        borderTop: '1px solid var(--border)',
                        fontSize: '0.65rem',
                        color: 'var(--text-secondary)',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap'
                      }}>
                        {result.filename}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
              <div style={{ fontSize: '4rem', marginBottom: '1rem', opacity: 0.5 }}>🔍</div>
              <h3 style={{ color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                Chưa có kết quả
              </h3>
              <p style={{ color: 'var(--text-secondary)', margin: 0 }}>
                Upload ảnh cá và nhấn Tìm kiếm để bắt đầu
              </p>
            </div>
          )}

          {results && (
            <div className="card" style={{ marginTop: '1rem' }}>
              <h3 className="card-title">Trọng số đã dùng</h3>
              <div style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: '0.75rem'
              }}>
                {Object.entries(results.weights).map(([feature, weight]) => (
                  <div key={feature} style={{
                    textAlign: 'center',
                    padding: '0.5rem 1rem',
                    background: 'var(--bg-secondary)',
                    borderRadius: '8px'
                  }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{featureLabels[feature]}</div>
                    <div style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--primary)' }}>
                      {Math.round(weight * 100)}%
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Search;
