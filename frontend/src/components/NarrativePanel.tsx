import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  MessageSquare, 
  Send, 
  AlertTriangle, 
  CheckCircle2, 
  Sparkles,
  RefreshCw,
  Zap
} from 'lucide-react';
import type { NarrativeResponse, ChartRecommendation } from '../types';

interface NarrativePanelProps {
  narrative: NarrativeResponse | null;
  selectedChart: ChartRecommendation | null;
  onGenerateNarrative: (refinement?: string, customPrompt?: string) => Promise<void>;
  onRefineNarrative: (instruction: string) => Promise<void>;
  isLoading: boolean;
}

const refinementOptions = [
  { key: 'trends', label: 'Trends', icon: '📈' },
  { key: 'outliers', label: 'Outliers', icon: '⚠️' },
  { key: 'compare', label: 'Compare', icon: '⚖️' },
  { key: 'summary', label: 'Summary', icon: '📋' },
  { key: 'detailed', label: 'Detailed', icon: '🔍' },
  { key: 'simple', label: 'Simple', icon: '✨' },
];

export function NarrativePanel({
  narrative,
  selectedChart,
  onGenerateNarrative,
  onRefineNarrative,
  isLoading,
}: NarrativePanelProps) {
  const [customPrompt, setCustomPrompt] = useState('');
  const [selectedRefinement, setSelectedRefinement] = useState<string | null>(null);

  const handleQuickRefinement = async (refinement: string) => {
    setSelectedRefinement(refinement);
    await onGenerateNarrative(refinement);
    setSelectedRefinement(null);
  };

  const handleCustomPrompt = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!customPrompt.trim()) return;
    
    if (narrative) {
      await onRefineNarrative(customPrompt);
    } else {
      await onGenerateNarrative(undefined, customPrompt);
    }
    setCustomPrompt('');
  };

  return (
    <div className="space-y-6">
      {/* Generate Narrative Button */}
      {selectedChart && !narrative && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card p-6"
        >
          <button
            onClick={() => onGenerateNarrative()}
            disabled={isLoading}
            className="w-full py-4 px-6 rounded-xl bg-gradient-to-r from-teal to-violet 
                       font-display font-semibold text-lg flex items-center justify-center gap-3
                       hover:shadow-glow transition-shadow disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <>
                <RefreshCw className="w-5 h-5 animate-spin" />
                Generating Narrative...
              </>
            ) : (
              <>
                <Sparkles className="w-5 h-5" />
                Generate Narrative
              </>
            )}
          </button>
        </motion.div>
      )}

      {/* Narrative Display */}
      <AnimatePresence mode="wait">
        {narrative && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="glass-card overflow-hidden"
          >
            <div className="p-4 border-b border-steel/20 flex items-center justify-between">
              <h3 className="text-lg font-display font-semibold flex items-center gap-2">
                <MessageSquare className="w-5 h-5 text-violet" />
                Generated Narrative
              </h3>
              <button
                onClick={() => onGenerateNarrative()}
                disabled={isLoading}
                className="p-2 rounded-lg hover:bg-navy transition-colors disabled:opacity-50"
                title="Regenerate"
              >
                <RefreshCw className={`w-4 h-4 text-steel ${isLoading ? 'animate-spin' : ''}`} />
              </button>
            </div>

            <div className="p-6">
              {/* Main Narrative */}
              <motion.div
                key={narrative.narrative}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="relative"
              >
                <div className="absolute -left-3 top-0 bottom-0 w-1 rounded-full bg-gradient-to-b from-teal via-violet to-coral" />
                <p className="text-xl leading-relaxed text-silver pl-4 font-medium">
                  {narrative.narrative}
                </p>
              </motion.div>

              {/* Narrative Grounding Accuracy */}
              {narrative?.grounding && (
                <div className="mt-6 p-4 rounded-xl bg-navy/50 border border-steel/20">
                  <h4 className="text-sm font-semibold text-silver mb-3">
                    Narrative Grounding Accuracy
                  </h4>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-3 rounded-lg bg-teal/10 border border-teal/20">
                      <p className="text-xs text-steel">Accuracy</p>
                      <p className="text-xl font-bold text-teal">
                        {narrative.grounding.accuracy_score}%
                      </p>
                    </div>

                    <div className="p-3 rounded-lg bg-midnight/40 border border-steel/20">
                      <p className="text-xs text-steel">Grounded</p>
                      <p
                        className={`text-xl font-bold ${
                          narrative.grounding.is_grounded ? 'text-teal' : 'text-coral'
                        }`}
                      >
                        {narrative.grounding.is_grounded ? 'Yes' : 'No'}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Grounding Status */}
              <div className="mt-6 space-y-4">
                <div className="flex items-start gap-3">
                  {narrative.grounding.is_grounded ? (
                    <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-teal/10 border border-teal/30">
                      <CheckCircle2 className="w-4 h-4 text-teal" />
                      <span className="text-sm text-teal">All insights are supported by the data</span>
                    </div>
                  ) : (
                    <div className="flex-1 p-3 rounded-lg bg-gold/10 border border-gold/30">
                      <div className="flex items-center gap-2 mb-2">
                        <AlertTriangle className="w-4 h-4 text-gold" />
                        <span className="text-sm font-medium text-gold">Potential Issues</span>
                      </div>
                      <ul className="text-sm text-gold/80 space-y-1">
                        {narrative.grounding.warnings.map((warning, i) => (
                          <li key={i}>• {warning}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {narrative.grounding.verified_claims?.length > 0 && (
                  <div className="p-4 rounded-xl bg-navy/50 border border-teal/20">
                    <h4 className="text-sm font-semibold text-teal mb-2">Verified Claims</h4>
                    <ul className="text-sm text-steel space-y-1">
                      {narrative.grounding.verified_claims.map((claim, idx) => (
                        <li key={idx}>• {claim}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {narrative.evaluation && (
                  <div className="p-4 rounded-xl bg-navy/50 border border-steel/20">
                    <h4 className="text-sm font-semibold text-steel mb-3">Narrative Quality Metrics</h4>

                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                      <div className="rounded-lg bg-midnight/40 p-3">
                        <p className="text-steel/70">Readability</p>
                        <p className="text-silver font-semibold">{narrative.evaluation.readability_score}</p>
                      </div>

                      <div className="rounded-lg bg-midnight/40 p-3">
                        <p className="text-steel/70">Coherence</p>
                        <p className="text-silver font-semibold">{narrative.evaluation.coherence_score}</p>
                      </div>

                      <div className="rounded-lg bg-midnight/40 p-3">
                        <p className="text-steel/70">Words</p>
                        <p className="text-silver font-semibold">{narrative.evaluation.word_count}</p>
                      </div>

                      <div className="rounded-lg bg-midnight/40 p-3">
                        <p className="text-steel/70">Sentences</p>
                        <p className="text-silver font-semibold">{narrative.evaluation.sentence_count}</p>
                      </div>

                      <div className="rounded-lg bg-midnight/40 p-3">
                        <p className="text-steel/70">Avg Sentence Length</p>
                        <p className="text-silver font-semibold">{narrative.evaluation.avg_sentence_length}</p>
                      </div>
                    </div>

                    {narrative.evaluation.risk_warnings?.length > 0 && (
                      <div className="mt-4 p-3 rounded-lg bg-coral/10 border border-coral/30">
                        <h5 className="text-sm font-semibold text-coral mb-2">Risk Warnings</h5>
                        <ul className="text-sm text-steel space-y-1">
                          {narrative.evaluation.risk_warnings.map((warning, idx) => (
                            <li key={idx}>• {warning}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Refinement Applied */}
              {narrative.refinement_applied && (
                <div className="mt-4 text-sm text-steel">
                  <span className="opacity-60">Focus:</span>{' '}
                  <span className="text-violet">{narrative.refinement_applied}</span>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Quick Refinements */}
      {(selectedChart || narrative) && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="glass-card p-6"
        >
          <h4 className="text-sm font-semibold text-steel mb-4 flex items-center gap-2">
            <Zap className="w-4 h-4 text-gold" />
            Quick Refinements
          </h4>
          
          <div className="flex flex-wrap gap-2">
            {refinementOptions.map((option) => (
              <button
                key={option.key}
                onClick={() => handleQuickRefinement(option.key)}
                disabled={isLoading || !selectedChart}
                className={`
                  px-4 py-2 rounded-xl text-sm font-medium transition-all duration-200
                  ${selectedRefinement === option.key 
                    ? 'bg-violet/20 border-2 border-violet text-violet' 
                    : 'bg-navy border border-steel/30 text-steel hover:border-steel/50 hover:text-silver'
                  }
                  disabled:opacity-50 disabled:cursor-not-allowed
                `}
              >
                <span className="mr-2">{option.icon}</span>
                {option.label}
              </button>
            ))}
          </div>
        </motion.div>
      )}

      {/* Custom Prompt Input */}
      {selectedChart && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="glass-card p-6"
        >
          <h4 className="text-sm font-semibold text-steel mb-4 flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-teal" />
            Custom Instructions
          </h4>
          
          <form onSubmit={handleCustomPrompt} className="flex gap-3">
            <input
              type="text"
              value={customPrompt}
              onChange={(e) => setCustomPrompt(e.target.value)}
              placeholder="e.g., 'compare before and after 2020' or 'focus on the highest values'"
              disabled={isLoading}
              className="flex-1 px-4 py-3 rounded-xl bg-navy border border-steel/30 
                        text-silver placeholder-steel/50 font-body
                        focus:outline-none focus:border-teal focus:ring-1 focus:ring-teal/50
                        disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={isLoading || !customPrompt.trim()}
              className="px-6 py-3 rounded-xl bg-teal text-midnight font-semibold
                        hover:shadow-glow transition-shadow
                        disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:shadow-none"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
          
          <p className="mt-3 text-xs text-steel/60">
            Try: "make it simpler", "emphasize the peak values", "compare categories", "focus on trends"
          </p>
        </motion.div>
      )}

      {/* Empty State */}
      {!selectedChart && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="glass-card p-12 text-center"
        >
          <MessageSquare className="w-16 h-16 mx-auto mb-4 text-steel/30" />
          <p className="text-steel">
            Select a chart to generate a narrative
          </p>
        </motion.div>
      )}
    </div>
  );
}
