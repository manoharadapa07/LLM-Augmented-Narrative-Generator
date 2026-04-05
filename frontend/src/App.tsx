import { useState, useCallback, useEffect, useRef, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  BarChart3,
  Upload,
  Table2,
  MessageSquare,
  Github,
  ChevronLeft,
  Sparkles,
} from 'lucide-react';
import { FileUpload, DataPreview, ChartPanel, NarrativePanel, ManualChartBuilder } from './components';
import * as api from './api';
import type {
  UploadResponse,
  ProfileResponse,
  ChartRecommendation,
  ChartResponse,
  NarrativeResponse,
} from './types';

type Tab = 'upload' | 'preview' | 'visualize' | 'narrative';

function App() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [preCleanProfile, setPreCleanProfile] = useState<ProfileResponse | null>(null);
  const [postCleanProfile, setPostCleanProfile] = useState<ProfileResponse | null>(null);

  const [recommendations, setRecommendations] = useState<ChartRecommendation[]>([]);
  const [currentChart, setCurrentChart] = useState<ChartResponse | null>(null);
  const [selectedRecommendation, setSelectedRecommendation] =
    useState<ChartRecommendation | null>(null);

  const [narrative, setNarrative] = useState<NarrativeResponse | null>(null);
  //const [cleaningMessage, setCleaningMessage] = useState<string | null>(null);
  const [cleaningResult, setCleaningResult] = useState<{
  message: string;
  cleaning_log: unknown[];
  rows_before: number;
  rows_after: number;
  columns_before?: number;
  columns_after?: number;
} | null>(null);
  const [chartFilter, setChartFilter] = useState<string>('all');

  const [activeTab, setActiveTab] = useState<Tab>('upload');
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingProfile, setIsLoadingProfile] = useState(false);
  const [isLoadingChart, setIsLoadingChart] = useState(false);
  const [isLoadingNarrative, setIsLoadingNarrative] = useState(false);
  const [columnTypes, setColumnTypes] = useState<Record<string, string>>({});

  const chartRequestIdRef = useRef(0);

  const handleSelectChart = useCallback(
    async (rec: ChartRecommendation) => {
      if (!sessionId) return;

      const requestId = ++chartRequestIdRef.current;

      setIsLoadingChart(true);
      setSelectedRecommendation(rec);
      setNarrative(null);

      try {
        const chartResult = await api.generateChart(
          sessionId,
          rec.chart_type,
          rec.columns,
          rec.title
        );

        if (requestId !== chartRequestIdRef.current) return;

        setCurrentChart(chartResult);
      } catch (error) {
        if (requestId !== chartRequestIdRef.current) return;
        console.error('Chart generation error:', error);
      } finally {
        if (requestId === chartRequestIdRef.current) {
          setIsLoadingChart(false);
        }
      }
    },
    [sessionId]
  );

  const handleUpload = useCallback(
    async (file: File) => {
      setIsLoading(true);
      try {
        const result = await api.uploadFile(file);
        setSessionId(result.session_id);
        setUploadData(result);
        setActiveTab('preview');

        setIsLoadingProfile(true);

        // Step 1: get profile BEFORE cleaning
        const rawProfile = await api.getProfile(result.session_id);
        setPreCleanProfile(rawProfile);

        // Step 2: clean dataset after upload
        const cleanResult = await api.cleanData(result.session_id, {
          remove_duplicates: true,
          trim_strings: true,
          handle_missing: 'fill',
          standardize_column_names: true,
          convert_types: true,
          normalize_missing_tokens: true,
        });

        setCleaningResult(cleanResult);
        console.log('CLEAN RESULT:', cleanResult);
        //setCleaningMessage('Dataset uploaded and cleaned successfully.');

        // Step 3: reload profile/recommendations/types/preview AFTER cleaning
        const [cleanedProfile, recsResult, typeResult, previewResult] = await Promise.all([
          api.getProfile(result.session_id),
          api.getChartRecommendations(result.session_id),
          api.getColumnTypes(result.session_id),
          api.getDataPreview(result.session_id),
        ]);

        setPostCleanProfile(cleanedProfile);
        setProfile(cleanedProfile);
        setRecommendations(recsResult.recommendations);
        setColumnTypes(typeResult.column_types);

        // update preview after cleaning
        setUploadData({
          ...result,
          preview: previewResult,
        });

        if (recsResult.recommendations.length > 0) {
          const firstRec = recsResult.recommendations[0];
          setSelectedRecommendation(firstRec);

          const requestId = ++chartRequestIdRef.current;
          setIsLoadingChart(true);

          try {
            const chartResult = await api.generateChart(
              result.session_id,
              firstRec.chart_type,
              firstRec.columns,
              firstRec.title
            );

            if (requestId === chartRequestIdRef.current) {
              setCurrentChart(chartResult);
            }
          } catch (error) {
            console.error('Initial chart generation error:', error);
          } finally {
            if (requestId === chartRequestIdRef.current) {
              setIsLoadingChart(false);
            }
          }
        }
      } catch (error) {
        console.error('Upload error:', error);
        throw error;
      } finally {
        setIsLoading(false);
        setIsLoadingProfile(false);
      }
    },
    []
  );

  const handleGenerateNarrative = useCallback(
    async (refinement?: string, customPrompt?: string) => {
      if (!sessionId || !selectedRecommendation) return;

      setIsLoadingNarrative(true);

      try {
        const result = await api.generateNarrative(
          sessionId,
          selectedRecommendation.chart_type,
          selectedRecommendation.columns,
          selectedRecommendation.title,
          refinement,
          customPrompt
        );
        setNarrative(result);
      } catch (error) {
        console.error('Narrative generation error:', error);
      } finally {
        setIsLoadingNarrative(false);
      }
    },
    [sessionId, selectedRecommendation]
  );

  const handleRefineNarrative = useCallback(
    async (instruction: string) => {
      if (!sessionId || !selectedRecommendation || !narrative) return;

      setIsLoadingNarrative(true);

      try {
        const result = await api.refineNarrative(
          sessionId,
          narrative.narrative,
          selectedRecommendation.chart_type,
          selectedRecommendation.columns,
          instruction
        );
        setNarrative(result);
      } catch (error) {
        console.error('Narrative refinement error:', error);
      } finally {
        setIsLoadingNarrative(false);
      }
    },
    [sessionId, selectedRecommendation, narrative]
  );

  const handleReset = () => {
    chartRequestIdRef.current += 1;
    setSessionId(null);
    setUploadData(null);
    setProfile(null);
    setPreCleanProfile(null);
    setPostCleanProfile(null);
    setRecommendations([]);
    setCurrentChart(null);
    setSelectedRecommendation(null);
    setNarrative(null);
    //setCleaningMessage(null);
    setCleaningResult(null);
    setChartFilter('all');
    setActiveTab('upload');
    setIsLoading(false);
    setIsLoadingProfile(false);
    setIsLoadingChart(false);
    setIsLoadingNarrative(false);
    setColumnTypes({});
  };

  const handleTabChange = async (tab: Tab) => {
    if (!sessionId && tab !== 'upload') return;

    setActiveTab(tab);

    if (
      (tab === 'visualize' || tab === 'narrative') &&
      !currentChart &&
      recommendations.length > 0
    ) {
      const fallbackRec = selectedRecommendation || recommendations[0];
      await handleSelectChart(fallbackRec);
    }
  };

  useEffect(() => {
    if (!selectedRecommendation && recommendations.length > 0) {
      setSelectedRecommendation(recommendations[0]);
    }
  }, [recommendations, selectedRecommendation]);

  const filteredRecommendations = useMemo(() => {
    if (chartFilter === 'all') return recommendations;
    return recommendations.filter((rec) => rec.chart_type === chartFilter);
  }, [recommendations, chartFilter]);

  const tabs: { id: Tab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: 'upload', label: 'Upload', icon: Upload },
    { id: 'preview', label: 'Data', icon: Table2 },
    { id: 'visualize', label: 'Visualize', icon: BarChart3 },
    { id: 'narrative', label: 'Narrative', icon: MessageSquare },
  ];

  return (
    <div className="min-h-screen">
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-teal/5 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-violet/5 rounded-full blur-3xl" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-coral/3 rounded-full blur-3xl" />
      </div>

      <header className="relative border-b border-steel/10">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              {sessionId && (
                <button
                  onClick={handleReset}
                  className="p-2 rounded-lg hover:bg-navy transition-colors text-steel hover:text-silver"
                >
                  <ChevronLeft className="w-5 h-5" />
                </button>
              )}
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal to-violet flex items-center justify-center">
                  <Sparkles className="w-5 h-5 text-white" />
                </div>
                <div>
                  <h1 className="text-xl font-display font-bold gradient-text">
                    DataViz Narrative
                  </h1>
                  <p className="text-xs text-steel">Turn data into stories</p>
                </div>
              </div>
            </div>

            <a
              href="https://github.com"
              target="_blank"
              rel="noopener noreferrer"
              className="p-2 rounded-lg hover:bg-navy transition-colors text-steel hover:text-silver"
            >
              <Github className="w-5 h-5" />
            </a>
          </div>
        </div>
      </header>

      {sessionId && (
        <nav className="relative border-b border-steel/10 bg-midnight/50 backdrop-blur-sm sticky top-0 z-10">
          <div className="max-w-7xl mx-auto px-6">
            <div className="flex gap-1">
              {tabs.map((tab) => {
                const isActive = activeTab === tab.id;
                const isDisabled = tab.id !== 'upload' && !sessionId;

                return (
                  <button
                    key={tab.id}
                    onClick={() => !isDisabled && handleTabChange(tab.id)}
                    disabled={isDisabled}
                    className={`
                      relative px-6 py-4 font-medium transition-colors flex items-center gap-2
                      ${isActive ? 'text-teal' : 'text-steel hover:text-silver'}
                      ${isDisabled ? 'opacity-50 cursor-not-allowed' : ''}
                    `}
                  >
                    <tab.icon className="w-4 h-4" />
                    {tab.label}
                    {isActive && (
                      <motion.div
                        layoutId="activeTab"
                        className="absolute bottom-0 left-0 right-0 h-0.5 bg-teal"
                      />
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        </nav>
      )}

      <main className="relative max-w-7xl mx-auto px-6 py-8">
        <AnimatePresence mode="wait">
          {activeTab === 'upload' && (
            <motion.div
              key="upload"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="py-12"
            >
              <div className="text-center mb-12">
                <motion.h2
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="text-4xl md:text-5xl font-display font-bold mb-4"
                >
                  Transform Data into
                  <span className="block gradient-text">Clear Stories</span>
                </motion.h2>
                <motion.p
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.1 }}
                  className="text-lg text-steel max-w-2xl mx-auto"
                >
                  Upload your dataset and let AI suggest visualizations and generate
                  data-grounded narratives that bring your numbers to life.
                </motion.p>
              </div>

              <FileUpload onUpload={handleUpload} isLoading={isLoading} />

              <motion.div
                initial={{ opacity: 0, y: 40 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto"
              >
                {[
                  {
                    icon: BarChart3,
                    title: 'Smart Charts',
                    description: 'AI recommends the best visualizations for your data',
                    color: 'teal',
                  },
                  {
                    icon: MessageSquare,
                    title: 'Grounded Narratives',
                    description: 'Generate stories that are anchored to your data',
                    color: 'violet',
                  },
                  {
                    icon: Sparkles,
                    title: 'Interactive Refinement',
                    description: 'Refine narratives with natural language prompts',
                    color: 'coral',
                  },
                ].map((feature, i) => (
                  <motion.div
                    key={feature.title}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.4 + i * 0.1 }}
                    className="glass-card p-6 text-center"
                  >
                    <div className={`w-12 h-12 rounded-xl bg-${feature.color}/10 flex items-center justify-center mx-auto mb-4`}>
                      <feature.icon className={`w-6 h-6 text-${feature.color}`} />
                    </div>
                    <h3 className="font-display font-semibold mb-2">{feature.title}</h3>
                    <p className="text-sm text-steel">{feature.description}</p>
                  </motion.div>
                ))}
              </motion.div>
            </motion.div>
          )}

          {activeTab === 'preview' && uploadData && (
            <motion.div
              key="preview"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
            >
              {cleaningResult && (
                <div className="mb-6 p-4 rounded-xl bg-teal/10 border border-teal/30">
                  <p className="text-teal font-medium">{cleaningResult.message}</p>

                  <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm text-steel">
                    <p>
                      <span className="font-semibold text-silver">Rows:</span>{' '}
                      {cleaningResult.rows_before} → {cleaningResult.rows_after}
                    </p>
                    {typeof cleaningResult.columns_before === 'number' &&
                      typeof cleaningResult.columns_after === 'number' && (
                        <p>
                          <span className="font-semibold text-silver">Columns:</span>{' '}
                          {cleaningResult.columns_before} → {cleaningResult.columns_after}
                        </p>
                      )}
                  </div>

                  {Array.isArray(cleaningResult.cleaning_log) &&
                    cleaningResult.cleaning_log.length > 0 && (
                      <div className="mt-4">
                        <p className="text-sm font-semibold text-silver mb-2">Cleaning Log</p>
                        <ul className="space-y-1 text-sm text-steel">
                          {cleaningResult.cleaning_log.map((item, index) => {
                            const logItem = item as Record<string, unknown>;
                            return (
                              <li key={index}>
                                • <span className="text-silver font-medium">{String(logItem.action ?? 'step')}</span>
                                {logItem.details ? ` — ${String(logItem.details)}` : ''}
                              </li>
                            );
                          })}
                        </ul>
                      </div>
                    )}
                </div>
              )}
              {/* {cleaningMessage && (
                <div className="mb-4 p-3 rounded-xl bg-teal/10 border border-teal/30 text-teal text-sm">
                  {cleaningMessage}
                </div>
              )} */}
              {preCleanProfile && postCleanProfile && (
                <div className="mb-6 p-4 rounded-xl bg-navy/50 border border-steel/20">
                  <p className="text-silver font-semibold mb-3">Before vs After Cleaning</p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                    <div className="p-3 rounded-lg bg-coral/10 border border-coral/20">
                      <p className="font-medium text-coral mb-2">Before Cleaning</p>
                      <p className="text-steel">
                        Missing Cells: {preCleanProfile.overview?.missing_cells ?? 0}
                      </p>
                      <p className="text-steel">
                        Missing %: {preCleanProfile.overview?.missing_percentage ?? 0}%
                      </p>
                      <p className="text-steel">
                        Duplicate Rows: {preCleanProfile.overview?.duplicate_rows ?? 0}
                      </p>
                      <p className="text-steel">
                        Completeness: {preCleanProfile.quality_score?.completeness ?? 0}%
                      </p>
                    </div>

                    <div className="p-3 rounded-lg bg-teal/10 border border-teal/20">
                      <p className="font-medium text-teal mb-2">After Cleaning</p>
                      <p className="text-steel">
                        Missing Cells: {postCleanProfile.overview?.missing_cells ?? 0}
                      </p>
                      <p className="text-steel">
                        Missing %: {postCleanProfile.overview?.missing_percentage ?? 0}%
                      </p>
                      <p className="text-steel">
                        Duplicate Rows: {postCleanProfile.overview?.duplicate_rows ?? 0}
                      </p>
                      <p className="text-steel">
                        Completeness: {postCleanProfile.quality_score?.completeness ?? 0}%
                      </p>
                    </div>
                  </div>
                </div>
              )}
              <DataPreview
                uploadData={uploadData}
                profile={profile}
                isLoadingProfile={isLoadingProfile}
              />
            </motion.div>
          )}

          {activeTab === 'visualize' && (
            <motion.div
              key="visualize"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
            >
              <div className="space-y-6">
                <ManualChartBuilder
                  sessionId={sessionId}
                  columnTypes={columnTypes}
                  isLoading={isLoadingChart}
                  onGenerateCustomChart={handleSelectChart}
                />

                <ChartPanel
                  recommendations={filteredRecommendations}
                  allRecommendations={recommendations}
                  chartFilter={chartFilter}
                  onFilterChange={setChartFilter}
                  onSelectChart={handleSelectChart}
                  currentChart={currentChart}
                  selectedRecommendation={selectedRecommendation}
                  isLoading={isLoadingChart}
                />
              </div>
            </motion.div>
          )}

          {activeTab === 'narrative' && (
            <motion.div
              key="narrative"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
            >
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="space-y-6">
                    <ManualChartBuilder
                      sessionId={sessionId}
                      columnTypes={columnTypes}
                      isLoading={isLoadingChart}
                      onGenerateCustomChart={handleSelectChart}
                    />

                    <ChartPanel
                      recommendations={filteredRecommendations}
                      allRecommendations={recommendations}
                      chartFilter={chartFilter}
                      onFilterChange={setChartFilter}
                      onSelectChart={handleSelectChart}
                      currentChart={currentChart}
                      selectedRecommendation={selectedRecommendation}
                      isLoading={isLoadingChart}
                    />
                  </div>

                <div>
                  <NarrativePanel
                    narrative={narrative}
                    selectedChart={selectedRecommendation}
                    onGenerateNarrative={handleGenerateNarrative}
                    onRefineNarrative={handleRefineNarrative}
                    isLoading={isLoadingNarrative}
                  />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <footer className="relative border-t border-steel/10 py-6 mt-12">
        <div className="max-w-7xl mx-auto px-6 text-center text-sm text-steel">
          <p>LLM Augmented Narrative Generator for Data Visualizations</p>
          <p className="mt-1 text-steel/60">
            California State University, Sacramento • Computer Science
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;