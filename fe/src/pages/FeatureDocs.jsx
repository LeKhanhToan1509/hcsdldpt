import { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { getFeatureInfo, extractFeature, getFeatures, preprocessDemo } from '../api';

function FeatureDocs() {
  const { featureType } = useParams();
  const [info, setInfo] = useState(null);
  const [features, setFeatures] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('pipeline');
  const [uploadedImage, setUploadedImage] = useState(null);
  const [visualization, setVisualization] = useState(null);
  const [extracting, setExtracting] = useState(false);

  // Pipeline states
  const [pipelineSteps, setPipelineSteps] = useState(null);
  const [currentStep, setCurrentStep] = useState(0);
  const [pipelineFile, setPipelineFile] = useState(null);

  useEffect(() => {
    async function fetchData() {
      setLoading(true);
      try {
        const [infoRes, featuresRes] = await Promise.all([
          getFeatureInfo(featureType),
          getFeatures()
        ]);
        setInfo(infoRes.data);
        setFeatures(featuresRes.data.features);
      } catch (err) {
        console.error('Error fetching feature info:', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
    setVisualization(null);
    setUploadedImage(null);
    setPipelineSteps(null);
    setCurrentStep(0);
  }, [featureType]);

  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setUploadedImage(URL.createObjectURL(file));
    setPipelineFile(file);
    setExtracting(true);

    try {
      const [featureRes, pipelineRes] = await Promise.all([
        extractFeature(featureType, file),
        preprocessDemo(file, featureType)
      ]);
      setVisualization(featureRes.data.visualization);
      if (pipelineRes.data.steps) {
        setPipelineSteps(pipelineRes.data.steps);
        setCurrentStep(0);
      }
    } catch (err) {
      console.error('Error:', err);
    } finally {
      setExtracting(false);
    }
  }, [featureType]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.jpg', '.jpeg', '.png'] },
    multiple: false
  });

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  if (!info) {
    return <div>Feature not found</div>;
  }

  const prepareHistogramData = () => {
    if (!visualization?.parts) return [];

    const data = [];
    for (let i = 0; i < 16; i++) {
      const item = { bin: i };
      Object.keys(visualization.parts).forEach(part => {
        item[`${part}_r`] = visualization.parts[part].r?.[i] || 0;
        item[`${part}_g`] = visualization.parts[part].g?.[i] || 0;
        item[`${part}_b`] = visualization.parts[part].b?.[i] || 0;
      });
      data.push(item);
    }
    return data;
  };

  const isTexture = visualization?.parts?.head?.lbp_histogram !== undefined;
  const isShape = visualization?.geometric !== undefined;
  const isHistogram = visualization?.parts?.head?.r !== undefined;

  return (
    <div>
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem' }}>
        {features.map(f => (
          <Link
            key={f.name}
            to={`/docs/${f.name}`}
            className={`btn ${f.name === featureType ? 'btn-primary' : 'btn-secondary'}`}
          >
            {f.name}
          </Link>
        ))}
      </div>

      <h1 className="page-title">{info.name}</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>{info.description}</p>

      <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.5rem' }}>
        <span className="badge badge-primary">{info.dimension} dimensions</span>
        <span className="badge badge-success">{info.count_in_db} images in DB</span>
      </div>

      <div className="tabs">
        <button
          className={`tab ${activeTab === 'pipeline' ? 'active' : ''}`}
          onClick={() => setActiveTab('pipeline')}
        >
          Pipeline Demo
        </button>
        <button
          className={`tab ${activeTab === 'try' ? 'active' : ''}`}
          onClick={() => setActiveTab('try')}
        >
          Feature Extraction
        </button>
        <button
          className={`tab ${activeTab === 'docs' ? 'active' : ''}`}
          onClick={() => setActiveTab('docs')}
        >
          Documentation
        </button>
      </div>

      {activeTab === 'docs' && (
        <div className="card markdown-content">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{info.readme}</ReactMarkdown>
        </div>
      )}

      {activeTab === 'pipeline' && (
        <div>
          <div className="card" style={{ marginBottom: '1rem' }}>
            <h3 className="card-title">Upload Ảnh Cá</h3>
            <div
              {...getRootProps()}
              className={`dropzone ${isDragActive ? 'active' : ''}`}
            >
              <input {...getInputProps()} />
              {uploadedImage ? (
                <img
                  src={uploadedImage}
                  alt="Uploaded"
                  style={{ maxWidth: '100%', maxHeight: '150px', borderRadius: '8px' }}
                />
              ) : (
                <>
                  <p style={{ fontSize: '2rem', margin: 0 }}>🐟</p>
                  <p style={{ margin: '0.5rem 0' }}>Kéo thả ảnh cá vào đây hoặc click để chọn</p>
                </>
              )}
            </div>
          </div>

          {extracting && (
            <div className="card" style={{ textAlign: 'center' }}>
              <div className="loading">Đang xử lý ảnh...</div>
            </div>
          )}

          {pipelineSteps && !extracting && (
            <>
              <div style={{
                display: 'flex',
                gap: '0.5rem',
                marginBottom: '1rem',
                flexWrap: 'wrap'
              }}>
                {pipelineSteps.map((step, idx) => (
                  <button
                    key={idx}
                    onClick={() => setCurrentStep(idx)}
                    className={`btn ${currentStep === idx ? 'btn-primary' : 'btn-secondary'}`}
                  >
                    Bước {step.step}
                  </button>
                ))}
              </div>

              <div className="card">
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '1rem',
                  marginBottom: '1rem',
                  borderBottom: '1px solid var(--border)',
                  paddingBottom: '1rem'
                }}>
                  <span style={{
                    background: 'var(--primary)',
                    color: 'white',
                    borderRadius: '50%',
                    width: '36px',
                    height: '36px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 'bold',
                    fontSize: '1.1rem'
                  }}>
                    {pipelineSteps[currentStep].step}
                  </span>
                  <h2 style={{ margin: 0 }}>{pipelineSteps[currentStep].title}</h2>
                </div>

                <p style={{
                  color: 'var(--text-secondary)',
                  marginBottom: '1.5rem',
                  lineHeight: '1.6'
                }}>
                  {pipelineSteps[currentStep].description}
                </p>

                <div style={{
                  display: 'grid',
                  gridTemplateColumns: pipelineSteps[currentStep].mask || pipelineSteps[currentStep].bbox_vis || pipelineSteps[currentStep].parts_vis
                    ? 'repeat(auto-fit, minmax(280px, 1fr))'
                    : '1fr',
                  gap: '1rem',
                  marginBottom: '1.5rem'
                }}>
                  <div>
                    <h4 style={{ marginBottom: '0.5rem', fontSize: '0.9rem' }}>Kết quả</h4>
                    <img
                      src={`data:image/jpeg;base64,${pipelineSteps[currentStep].image}`}
                      alt={pipelineSteps[currentStep].title}
                      style={{
                        maxWidth: '100%',
                        borderRadius: '8px',
                        border: '1px solid var(--border)'
                      }}
                    />
                  </div>

                  {pipelineSteps[currentStep].mask && (
                    <div>
                      <h4 style={{ marginBottom: '0.5rem', fontSize: '0.9rem' }}>Mask</h4>
                      <img
                        src={`data:image/jpeg;base64,${pipelineSteps[currentStep].mask}`}
                        alt="Mask"
                        style={{
                          maxWidth: '100%',
                          borderRadius: '8px',
                          border: '1px solid var(--border)'
                        }}
                      />
                    </div>
                  )}

                  {pipelineSteps[currentStep].bbox_vis && (
                    <div>
                      <h4 style={{ marginBottom: '0.5rem', fontSize: '0.9rem' }}>Bounding Box</h4>
                      <img
                        src={`data:image/jpeg;base64,${pipelineSteps[currentStep].bbox_vis}`}
                        alt="Bounding Box"
                        style={{
                          maxWidth: '100%',
                          borderRadius: '8px',
                          border: '1px solid var(--border)'
                        }}
                      />
                    </div>
                  )}

                  {pipelineSteps[currentStep].parts_vis && (
                    <div>
                      <h4 style={{ marginBottom: '0.5rem', fontSize: '0.9rem' }}>Phân vùng Head/Body/Tail</h4>
                      <img
                        src={`data:image/jpeg;base64,${pipelineSteps[currentStep].parts_vis}`}
                        alt="Parts"
                        style={{
                          maxWidth: '100%',
                          borderRadius: '8px',
                          border: '1px solid var(--border)'
                        }}
                      />
                    </div>
                  )}
                </div>

                {pipelineSteps[currentStep].details && (
                  <div style={{
                    background: 'var(--bg-secondary)',
                    padding: '1rem',
                    borderRadius: '8px',
                    marginBottom: '1rem'
                  }}>
                    <h4 style={{ marginBottom: '0.5rem', fontSize: '0.9rem' }}>Chi tiết kỹ thuật</h4>
                    <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                      <tbody>
                        {Object.entries(pipelineSteps[currentStep].details).map(([key, value]) => (
                          <tr key={key}>
                            <td style={{
                              padding: '0.25rem 0',
                              fontWeight: '500',
                              width: '150px',
                              fontSize: '0.9rem'
                            }}>
                              {key}:
                            </td>
                            <td style={{ padding: '0.25rem 0', fontFamily: 'monospace', fontSize: '0.85rem' }}>
                              {value}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center'
                }}>
                  <button
                    className="btn btn-secondary"
                    disabled={currentStep === 0}
                    onClick={() => setCurrentStep(prev => prev - 1)}
                  >
                    ← Bước trước
                  </button>
                  <span style={{ color: 'var(--text-secondary)' }}>
                    {currentStep + 1} / {pipelineSteps.length}
                  </span>
                  <button
                    className="btn btn-primary"
                    disabled={currentStep === pipelineSteps.length - 1}
                    onClick={() => setCurrentStep(prev => prev + 1)}
                  >
                    Bước tiếp →
                  </button>
                </div>
              </div>

              <div className="card" style={{ marginTop: '1rem' }}>
                <h4 style={{ marginBottom: '0.75rem' }}>Tổng quan Pipeline</h4>
                <div style={{
                  display: 'flex',
                  overflowX: 'auto',
                  gap: '0.5rem',
                  paddingBottom: '0.5rem'
                }}>
                  {pipelineSteps.map((step, idx) => (
                    <div
                      key={idx}
                      onClick={() => setCurrentStep(idx)}
                      style={{
                        cursor: 'pointer',
                        textAlign: 'center',
                        minWidth: '100px',
                        padding: '0.5rem',
                        borderRadius: '8px',
                        border: currentStep === idx ? '2px solid var(--primary)' : '1px solid var(--border)',
                        background: currentStep === idx ? 'var(--bg-secondary)' : 'transparent'
                      }}
                    >
                      <img
                        src={`data:image/jpeg;base64,${step.image}`}
                        alt={step.title}
                        style={{
                          width: '80px',
                          height: '50px',
                          objectFit: 'contain',
                          borderRadius: '4px'
                        }}
                      />
                      <p style={{
                        margin: '0.25rem 0 0',
                        fontSize: '0.7rem',
                        color: currentStep === idx ? 'var(--primary)' : 'var(--text-secondary)'
                      }}>
                        {step.step}. {step.title.split(' ')[0]}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}

          {!pipelineSteps && !extracting && (
            <div className="card" style={{ textAlign: 'center', padding: '2rem' }}>
              <p style={{ color: 'var(--text-secondary)' }}>
                Upload ảnh cá để xem từng bước xử lý của pipeline
              </p>
            </div>
          )}
        </div>
      )}

      {activeTab === 'try' && (
        <div className="two-column">
          <div>
            <div className="card">
              <h3 className="card-title">Upload Image</h3>
              <div
                {...getRootProps()}
                className={`dropzone ${isDragActive ? 'active' : ''}`}
              >
                <input {...getInputProps()} />
                {uploadedImage ? (
                  <img
                    src={uploadedImage}
                    alt="Uploaded"
                    style={{ maxWidth: '100%', maxHeight: '200px', borderRadius: '8px' }}
                  />
                ) : (
                  <>
                    <p style={{ fontSize: '2rem' }}>📁</p>
                    <p>Drop image here or click to upload</p>
                  </>
                )}
              </div>
            </div>
          </div>

          <div>
            <div className="card">
              <h3 className="card-title">Feature Visualization</h3>
              {extracting ? (
                <div className="loading">Extracting features...</div>
              ) : visualization ? (
                <>
                  {/* HISTOGRAM VISUALIZATION */}
                  {visualization.parts && isHistogram && (
                    <>
                      <div style={{ marginBottom: '1rem' }}>
                        {Object.entries(visualization.parts).map(([part, data]) => (
                          <div key={part} style={{ marginBottom: '0.5rem' }}>
                            <strong>{part}:</strong> {data.pixel_count} pixels
                          </div>
                        ))}
                      </div>

                      <h4>RGB Histogram - Head</h4>
                      <ResponsiveContainer width="100%" height={150}>
                        <BarChart data={prepareHistogramData()}>
                          <XAxis dataKey="bin" />
                          <YAxis />
                          <Tooltip />
                          <Bar dataKey="head_r" fill="#ef4444" />
                          <Bar dataKey="head_g" fill="#22c55e" />
                          <Bar dataKey="head_b" fill="#3b82f6" />
                        </BarChart>
                      </ResponsiveContainer>

                      <h4>RGB Histogram - Body</h4>
                      <ResponsiveContainer width="100%" height={150}>
                        <BarChart data={prepareHistogramData()}>
                          <XAxis dataKey="bin" />
                          <YAxis />
                          <Tooltip />
                          <Bar dataKey="body_r" fill="#ef4444" />
                          <Bar dataKey="body_g" fill="#22c55e" />
                          <Bar dataKey="body_b" fill="#3b82f6" />
                        </BarChart>
                      </ResponsiveContainer>

                      <h4>RGB Histogram - Tail</h4>
                      <ResponsiveContainer width="100%" height={150}>
                        <BarChart data={prepareHistogramData()}>
                          <XAxis dataKey="bin" />
                          <YAxis />
                          <Tooltip />
                          <Bar dataKey="tail_r" fill="#ef4444" />
                          <Bar dataKey="tail_g" fill="#22c55e" />
                          <Bar dataKey="tail_b" fill="#3b82f6" />
                        </BarChart>
                      </ResponsiveContainer>
                    </>
                  )}

                  {/* SHAPE VISUALIZATION */}
                  {visualization.geometric && (
                    <>
                      <h4 style={{ marginBottom: '0.5rem' }}>Geometric Features</h4>
                      <div style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(2, 1fr)',
                        gap: '0.5rem',
                        marginBottom: '1rem'
                      }}>
                        {Object.entries(visualization.geometric).map(([key, value]) => (
                          <div key={key} style={{
                            background: 'var(--bg-secondary)',
                            padding: '0.5rem',
                            borderRadius: '4px'
                          }}>
                            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                              {key}
                            </div>
                            <div style={{ fontWeight: '600' }}>
                              {typeof value === 'number' ? value.toFixed(3) : value}
                            </div>
                          </div>
                        ))}
                      </div>

                      <h4 style={{ marginBottom: '0.5rem' }}>Hu Moments (7 giá trị)</h4>
                      <ResponsiveContainer width="100%" height={100}>
                        <BarChart data={visualization.hu_moments.map((v, i) => ({ idx: `h${i+1}`, value: v }))}>
                          <XAxis dataKey="idx" />
                          <YAxis domain={[-1, 1]} />
                          <Tooltip />
                          <Bar dataKey="value" fill="#8b5cf6" />
                        </BarChart>
                      </ResponsiveContainer>

                      <h4 style={{ marginBottom: '0.5rem', marginTop: '1rem' }}>Fourier Descriptors (16 giá trị)</h4>
                      <ResponsiveContainer width="100%" height={100}>
                        <BarChart data={visualization.fourier_descriptors.map((v, i) => ({ idx: i, value: v }))}>
                          <XAxis dataKey="idx" />
                          <YAxis domain={[0, 1]} />
                          <Tooltip />
                          <Bar dataKey="value" fill="#06b6d4" />
                        </BarChart>
                      </ResponsiveContainer>

                      {visualization.raw && (
                        <div style={{ marginTop: '1rem', fontSize: '0.85rem' }}>
                          <strong>Raw:</strong> Area = {visualization.raw.area}px²,
                          Perimeter = {visualization.raw.perimeter.toFixed(1)}px
                        </div>
                      )}
                    </>
                  )}

                  {/* TEXTURE VISUALIZATION */}
                  {visualization.parts && visualization.parts.head?.lbp_histogram && (
                    <>
                      <div style={{ marginBottom: '1rem' }}>
                        {Object.entries(visualization.parts).map(([part, data]) => (
                          <div key={part} style={{ marginBottom: '0.5rem' }}>
                            <strong>{part}:</strong> {data.pixel_count} pixels
                          </div>
                        ))}
                      </div>

                      <h4 style={{ marginBottom: '0.5rem' }}>LBP Histogram (Local Binary Pattern)</h4>
                      <ResponsiveContainer width="100%" height={120}>
                        <BarChart data={visualization.parts.head.lbp_histogram.map((v, i) => ({
                          bin: i,
                          head: v,
                          body: visualization.parts.body.lbp_histogram[i],
                          tail: visualization.parts.tail.lbp_histogram[i]
                        }))}>
                          <XAxis dataKey="bin" />
                          <YAxis />
                          <Tooltip />
                          <Bar dataKey="head" fill="#f97316" name="Head" />
                          <Bar dataKey="body" fill="#8b5cf6" name="Body" />
                          <Bar dataKey="tail" fill="#06b6d4" name="Tail" />
                        </BarChart>
                      </ResponsiveContainer>

                      <h4 style={{ marginBottom: '0.5rem', marginTop: '1rem' }}>GLCM Statistics</h4>
                      <div style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(2, 1fr)',
                        gap: '0.75rem'
                      }}>
                        {['head', 'body', 'tail'].map(part => (
                          <div key={part} style={{
                            background: 'var(--bg-secondary)',
                            padding: '0.75rem',
                            borderRadius: '8px'
                          }}>
                            <h5 style={{ marginBottom: '0.5rem', textTransform: 'capitalize' }}>{part}</h5>
                            <div style={{ fontSize: '0.8rem' }}>
                              <div>Contrast: {visualization.parts[part].glcm.contrast_h.toFixed(3)}</div>
                              <div>Correlation: {visualization.parts[part].glcm.correlation_h.toFixed(3)}</div>
                              <div>Energy: {visualization.parts[part].glcm.energy_h.toFixed(3)}</div>
                              <div>Homogeneity: {visualization.parts[part].glcm.homogeneity_h.toFixed(3)}</div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </>
                  )}

                  <div style={{ marginTop: '1rem' }}>
                    <strong>Feature Vector ({visualization.feature_vector?.length} chiều):</strong>
                    <pre style={{
                      background: 'var(--bg-secondary)',
                      padding: '0.5rem',
                      borderRadius: '4px',
                      fontSize: '0.75rem',
                      maxHeight: '100px',
                      overflow: 'auto'
                    }}>
                      [{visualization.feature_vector?.slice(0, 20).map(v => v.toFixed(4)).join(', ')}...]
                    </pre>
                  </div>
                </>
              ) : (
                <p style={{ color: 'var(--text-secondary)' }}>
                  Upload an image to see the extracted features
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default FeatureDocs;
