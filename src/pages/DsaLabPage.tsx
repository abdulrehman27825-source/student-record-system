import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowRight,
  BarChart3,
  Cpu,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
  SlidersHorizontal,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { dsaLabApi } from '../api/dsa';
import { EmptyState } from '../components/common/EmptyState';
import { TableSkeleton } from '../components/common/Skeleton';
import { useToast } from '../context/ToastContext';
import type {
  BenchmarkResponse,
  DsaLabRunResponse,
  DsaLabStudentItem,
  StructureLabResponse,
} from '../types/dsa';

type LabTab = 'visualizer' | 'benchmarks' | 'structures';
type VisualizerMode = 'sort' | 'search';

interface TreeNodeView {
  key: number | string;
  count: number;
  height: number;
  left: TreeNodeView | null;
  right: TreeNodeView | null;
}

const TreeBranch: React.FC<{ node: TreeNodeView | null; depth?: number }> = ({
  node,
  depth = 0,
}) => {
  if (!node || depth > 5) return null;
  return (
    <div className="flex flex-col items-center">
      <div className="rounded-lg border border-[#1D4ED8]/40 bg-white px-2.5 py-1 text-center shadow-xs dark:border-[#1D4ED8]/60 dark:bg-slate-800">
        <div className="font-mono text-xs font-bold text-[#0F2547] dark:text-slate-100 tabular-nums">
          {String(node.key)}
        </div>
        <div className="text-[10px] text-slate-500 dark:text-slate-400">
          n={node.count} · h={node.height}
        </div>
      </div>
      {(node.left || node.right) && (
        <div className="mt-2 grid grid-cols-2 gap-3 border-t border-slate-200 pt-2 dark:border-slate-700">
          <div className="flex justify-center">
            {node.left ? (
              <TreeBranch node={node.left} depth={depth + 1} />
            ) : (
              <span className="text-[10px] text-slate-400">null</span>
            )}
          </div>
          <div className="flex justify-center">
            {node.right ? (
              <TreeBranch node={node.right} depth={depth + 1} />
            ) : (
              <span className="text-[10px] text-slate-400">null</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default function DsaLabPage() {
  const { showToast } = useToast();
  const [activeTab, setActiveTab] = useState<LabTab>('visualizer');

  // Sort & Search Visualizer state
  const [mode, setMode] = useState<VisualizerMode>('sort');
  const [sortAlgo, setSortAlgo] = useState('merge');
  const [sortBy, setSortBy] = useState('cgpa');
  const [ascending, setAscending] = useState(false);
  const [searchAlgo, setSearchAlgo] = useState('binary_iterative');
  const [searchField, setSearchField] = useState('student_code');
  const [searchTarget, setSearchTarget] = useState('CS-2024-001');
  const [datasetSize, setDatasetSize] = useState(16);

  const [labLoading, setLabLoading] = useState(false);
  const [labRun, setLabRun] = useState<DsaLabRunResponse | null>(null);
  const [stepIdx, setStepIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(400);

  // Benchmark state
  const [benchSortBy, setBenchSortBy] = useState('cgpa');
  const [benchLoading, setBenchLoading] = useState(false);
  const [benchmark, setBenchmark] = useState<BenchmarkResponse | null>(null);

  // Structure Inspector state
  const [structureName, setStructureName] = useState('hash_table');
  const [structSize, setStructSize] = useState(12);
  const [hashStrategy, setHashStrategy] = useState<'chaining' | 'open_addressing'>('chaining');
  const [rangeLow, setRangeLow] = useState(3.0);
  const [rangeHigh, setRangeHigh] = useState(4.0);
  const [structLoading, setStructLoading] = useState(false);
  const [structResult, setStructResult] = useState<StructureLabResponse | null>(null);

  const runVisualizer = async () => {
    setLabLoading(true);
    setPlaying(false);
    try {
      const res =
        mode === 'sort'
          ? await dsaLabApi.runSort({
              algorithm: sortAlgo,
              sort_by: sortBy,
              ascending,
              dataset_size: datasetSize,
            })
          : await dsaLabApi.runSearch({
              algorithm: searchAlgo,
              field: searchField,
              target: searchTarget.trim() || 'CS-2024-001',
              dataset_size: datasetSize,
            });
      setLabRun(res);
      setStepIdx(0);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to run DSA lab.', 'error');
    } finally {
      setLabLoading(false);
    }
  };

  const runBenchmark = async () => {
    setBenchLoading(true);
    try {
      const res = await dsaLabApi.benchmark(benchSortBy);
      setBenchmark(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Benchmark failed.', 'error');
    } finally {
      setBenchLoading(false);
    }
  };

  const runStructure = async () => {
    setStructLoading(true);
    try {
      const res = await dsaLabApi.runStructure({
        structure: structureName,
        dataset_size: structSize,
        hash_strategy: hashStrategy,
        range_low: rangeLow,
        range_high: rangeHigh,
      });
      setStructResult(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Structure inspection failed.', 'error');
    } finally {
      setStructLoading(false);
    }
  };

  // Auto-run initial visualizer once on mount
  useEffect(() => {
    void runVisualizer();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Playback timer
  useEffect(() => {
    if (!playing || !labRun || labRun.trace.length === 0) return;
    if (stepIdx >= labRun.trace.length - 1) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => {
      setStepIdx((prev) => Math.min(prev + 1, labRun.trace.length - 1));
    }, speedMs);
    return () => window.clearTimeout(timer);
  }, [playing, stepIdx, speedMs, labRun]);

  const currentStep = labRun?.trace[stepIdx] ?? null;

  const benchmarkChartData = useMemo(() => {
    if (!benchmark) return [];
    const byAlgo: Record<string, Record<string, string | number>> = {};
    for (const entry of benchmark.entries) {
      if (!byAlgo[entry.algorithm]) {
        byAlgo[entry.algorithm] = { algorithm: entry.algorithm };
      }
      byAlgo[entry.algorithm][`n=${entry.input_size}`] = entry.comparisons;
    }
    return Object.values(byAlgo);
  }, [benchmark]);

  return (
    <div className="space-y-6">
      {/* Header & Mode Switcher */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            Interactive Python DSA Laboratory
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Inspect live algorithm traces, Big-O complexities, and manual data structures backed by real student records.
          </p>
        </div>

        <div role="tablist" aria-label="DSA Lab sections" className="flex flex-wrap gap-2">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'visualizer'}
            onClick={() => setActiveTab('visualizer')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-medium whitespace-nowrap ${
              activeTab === 'visualizer'
                ? 'bg-[#0F2547] text-white'
                : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            <Cpu className="h-3.5 w-3.5" aria-hidden="true" />
            Sort & Search Trace
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'benchmarks'}
            onClick={() => {
              setActiveTab('benchmarks');
              if (!benchmark) void runBenchmark();
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-medium whitespace-nowrap ${
              activeTab === 'benchmarks'
                ? 'bg-[#0F2547] text-white'
                : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            <BarChart3 className="h-3.5 w-3.5" aria-hidden="true" />
            Benchmarks
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'structures'}
            onClick={() => {
              setActiveTab('structures');
              if (!structResult) void runStructure();
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-medium whitespace-nowrap ${
              activeTab === 'structures'
                ? 'bg-[#0F2547] text-white'
                : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
            Data Structures
          </button>
        </div>
      </section>

      {/* TAB 1: SORT & SEARCH VISUALIZER */}
      {activeTab === 'visualizer' && (
        <div className="space-y-5">
          <section className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <div>
                <label htmlFor="lab-mode" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                  Operation
                </label>
                <select
                  id="lab-mode"
                  value={mode}
                  onChange={(e) => setMode(e.target.value as VisualizerMode)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                >
                  <option value="sort">Sorting</option>
                  <option value="search">Searching</option>
                </select>
              </div>

              {mode === 'sort' ? (
                <>
                  <div>
                    <label htmlFor="lab-sort-algo" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      Algorithm
                    </label>
                    <select
                      id="lab-sort-algo"
                      value={sortAlgo}
                      onChange={(e) => setSortAlgo(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="bubble">Bubble Sort</option>
                      <option value="selection">Selection Sort</option>
                      <option value="insertion">Insertion Sort</option>
                      <option value="merge">Merge Sort</option>
                      <option value="quick">Quick Sort</option>
                      <option value="heap">Heap Sort</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="lab-sort-by" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      Sort Key
                    </label>
                    <select
                      id="lab-sort-by"
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="cgpa">CGPA</option>
                      <option value="full_name">Full Name</option>
                      <option value="student_code">Student ID</option>
                      <option value="enrollment_date">Enrollment Date</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="lab-sort-dir" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      Order
                    </label>
                    <select
                      id="lab-sort-dir"
                      value={ascending ? 'asc' : 'desc'}
                      onChange={(e) => setAscending(e.target.value === 'asc')}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="desc">Descending</option>
                      <option value="asc">Ascending</option>
                    </select>
                  </div>
                </>
              ) : (
                <>
                  <div>
                    <label htmlFor="lab-search-algo" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      Algorithm
                    </label>
                    <select
                      id="lab-search-algo"
                      value={searchAlgo}
                      onChange={(e) => setSearchAlgo(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="linear">Linear Search</option>
                      <option value="binary_iterative">Binary Search (Iterative)</option>
                      <option value="binary_recursive">Binary Search (Recursive)</option>
                      <option value="hash">Hash Table Lookup</option>
                      <option value="bst">BST Search</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="lab-search-field" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      Search Key
                    </label>
                    <select
                      id="lab-search-field"
                      value={searchField}
                      onChange={(e) => setSearchField(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="student_code">Student ID</option>
                      <option value="full_name">Full Name</option>
                      <option value="cgpa">CGPA</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="lab-search-target" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      Target Value
                    </label>
                    <input
                      id="lab-search-target"
                      type="text"
                      value={searchTarget}
                      onChange={(e) => setSearchTarget(e.target.value)}
                      placeholder="CS-2024-001"
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                    />
                  </div>
                </>
              )}

              <div>
                <label htmlFor="lab-size" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                  Dataset Size (N={datasetSize})
                </label>
                <input
                  id="lab-size"
                  type="range"
                  min={5}
                  max={30}
                  value={datasetSize}
                  onChange={(e) => setDatasetSize(Number(e.target.value))}
                  className="mt-2.5 w-full accent-[#1D4ED8]"
                />
              </div>

              <div className="flex items-end">
                <button
                  type="button"
                  onClick={() => void runVisualizer()}
                  disabled={labLoading}
                  className="w-full rounded-lg bg-[#1D4ED8] px-4 py-2 text-sm font-medium text-white hover:bg-[#1E40AF] disabled:opacity-60 whitespace-nowrap"
                >
                  {labLoading ? 'Running...' : 'Execute Trace'}
                </button>
              </div>
            </div>
          </section>

          {labLoading ? (
            <TableSkeleton rows={6} cols={4} />
          ) : !labRun ? (
            <EmptyState
              title="Run an algorithm trace"
              description="Select a sorting or searching algorithm above to step through real student records."
            />
          ) : (
            <>
              {/* Metrics & Big-O Row */}
              <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Measured Execution Metrics
                  </h3>
                  <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                    <div>
                      <div className="text-xs text-slate-500">Input Size</div>
                      <div className="font-mono text-lg font-bold tabular-nums">
                        {labRun.metrics.input_size}
                      </div>
                    </div>
                    <div>
                      <div className="text-xs text-slate-500">Comparisons</div>
                      <div className="font-mono text-lg font-bold text-[#1D4ED8] tabular-nums">
                        {labRun.metrics.comparisons}
                      </div>
                    </div>
                    <div>
                      <div className="text-xs text-slate-500">Swaps / Writes</div>
                      <div className="font-mono text-lg font-bold text-[#0D9488] tabular-nums">
                        {labRun.metrics.swaps}
                      </div>
                    </div>
                    <div>
                      <div className="text-xs text-slate-500">Time (ms)</div>
                      <div className="font-mono text-lg font-bold tabular-nums">
                        {labRun.metrics.execution_time_ms}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Theoretical Big-O Complexity ({labRun.algorithm})
                  </h3>
                  <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {Object.entries(labRun.theoretical_complexity).map(([k, v]) => (
                      <div key={k}>
                        <div className="text-xs capitalize text-slate-500">{k.replace('_', ' ')}</div>
                        <div className="font-mono text-sm font-semibold text-slate-900 dark:text-slate-100">
                          {v}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </section>

              {/* Trace Player */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3 dark:border-slate-800">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => {
                        setPlaying(false);
                        setStepIdx(0);
                      }}
                      aria-label="Reset trace"
                      className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <RotateCcw className="h-4 w-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setPlaying(false);
                        setStepIdx((p) => Math.max(0, p - 1));
                      }}
                      aria-label="Previous step"
                      className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <SkipBack className="h-4 w-4" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setPlaying((p) => !p)}
                      disabled={labRun.trace.length === 0}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F2547] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#163361] disabled:opacity-50 whitespace-nowrap"
                    >
                      {playing ? (
                        <>
                          <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                          Pause
                        </>
                      ) : (
                        <>
                          <Play className="h-3.5 w-3.5" aria-hidden="true" />
                          Play Trace
                        </>
                      )}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setPlaying(false);
                        setStepIdx((p) => Math.min(labRun.trace.length - 1, p + 1));
                      }}
                      aria-label="Next step"
                      className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <SkipForward className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>

                  <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600 dark:text-slate-400">
                    <label className="flex items-center gap-2">
                      <span>Speed</span>
                      <input
                        type="range"
                        min={100}
                        max={1000}
                        step={50}
                        value={speedMs}
                        onChange={(e) => setSpeedMs(Number(e.target.value))}
                        className="w-24 accent-[#0D9488]"
                      />
                      <span className="font-mono tabular-nums">{speedMs}ms</span>
                    </label>
                    <span className="font-mono tabular-nums">
                      Step {labRun.trace.length > 0 ? stepIdx + 1 : 0} / {labRun.trace.length}
                    </span>
                  </div>
                </div>

                {currentStep && (
                  <div className="mt-4 space-y-4">
                    <div className="rounded-lg bg-slate-50 px-3.5 py-2.5 text-xs dark:bg-slate-800/70">
                      <span className="font-mono font-semibold text-[#1D4ED8] uppercase">
                        {currentStep.action}
                      </span>{' '}
                      · <span className="text-slate-700 dark:text-slate-200">{currentStep.note}</span>
                    </div>

                    <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-8">
                      {currentStep.snapshot.map((val, idx) => {
                        const isActive = currentStep.indices.includes(idx);
                        return (
                          <div
                            key={`${idx}-${String(val)}`}
                            className={`rounded-lg border px-2.5 py-2 text-center transition-colors ${
                              isActive
                                ? 'border-[#0D9488] bg-[#0D9488]/10 text-[#0F2547] dark:bg-[#0D9488]/20 dark:text-white'
                                : 'border-slate-200 bg-white text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
                            }`}
                          >
                            <div className="font-mono text-[10px] text-slate-400">[{idx}]</div>
                            <div className="mt-0.5 truncate font-mono text-xs font-semibold tabular-nums">
                              {String(val)}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {labRun.found_item && (
                  <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/60 dark:text-emerald-100">
                    Matched Record: <span className="font-mono font-semibold">{labRun.found_item.student_code}</span> ·{' '}
                    {labRun.found_item.full_name} · CGPA {labRun.found_item.cgpa.toFixed(2)}
                  </div>
                )}

                {/* Result Sequence */}
                <div className="mt-5 border-t border-slate-100 pt-4 dark:border-slate-800">
                  <h4 className="text-xs font-semibold text-slate-600 dark:text-slate-400">
                    Final Output Sequence ({labRun.result_items.length} records)
                  </h4>
                  <div className="mt-2 overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                        <tr>
                          <th className="py-1.5 pr-3">Code</th>
                          <th className="py-1.5 pr-3">Name</th>
                          <th className="py-1.5 pr-3">Dept</th>
                          <th className="py-1.5 text-right">CGPA</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {labRun.result_items.slice(0, 10).map((item) => (
                          <tr key={item.student_code}>
                            <td className="py-1.5 pr-3 font-mono font-medium text-[#1D4ED8]">
                              {item.student_code}
                            </td>
                            <td className="py-1.5 pr-3">{item.full_name}</td>
                            <td className="py-1.5 pr-3 text-slate-500">{item.department_code}</td>
                            <td className="py-1.5 text-right font-mono font-semibold tabular-nums">
                              {item.cgpa.toFixed(2)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </section>
            </>
          )}
        </div>
      )}

      {/* TAB 2: BENCHMARKS */}
      {activeTab === 'benchmarks' && (
        <div className="space-y-5">
          <section className="flex flex-wrap items-end justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <div>
              <label htmlFor="bench-sortby" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                Benchmark Key
              </label>
              <select
                id="bench-sortby"
                value={benchSortBy}
                onChange={(e) => setBenchSortBy(e.target.value)}
                className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="cgpa">CGPA</option>
                <option value="full_name">Full Name</option>
                <option value="student_code">Student ID</option>
              </select>
            </div>
            <button
              type="button"
              onClick={() => void runBenchmark()}
              disabled={benchLoading}
              className="rounded-lg bg-[#1D4ED8] px-4 py-2 text-sm font-medium text-white hover:bg-[#1E40AF] disabled:opacity-60 whitespace-nowrap"
            >
              {benchLoading ? 'Benchmarking...' : 'Run Benchmark Suite (N=10, 25, 50, 100)'}
            </button>
          </section>

          {benchLoading ? (
            <TableSkeleton rows={8} cols={5} />
          ) : !benchmark ? (
            <EmptyState
              title="Run benchmark suite"
              description="Compare comparisons, swaps, and wall-clock execution across all 6 sorting algorithms."
            />
          ) : (
            <>
              <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Comparisons Growth by Input Size (N)
                </h3>
                <div className="mt-4 h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={benchmarkChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="algorithm" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="n=25" fill="#94A3B8" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="n=50" fill="#1D4ED8" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="n=100" fill="#0F2547" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Algorithm</th>
                        <th className="px-4 py-3 text-right">N</th>
                        <th className="px-4 py-3">Average Big-O</th>
                        <th className="px-4 py-3 text-right">Comparisons</th>
                        <th className="px-4 py-3 text-right">Swaps</th>
                        <th className="px-4 py-3 text-right">Time (ms)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {benchmark.entries.map((row) => (
                        <tr key={`${row.algorithm}-${row.input_size}`}>
                          <td className="px-4 py-2.5 font-medium capitalize">{row.algorithm} Sort</td>
                          <td className="px-4 py-2.5 text-right font-mono tabular-nums">{row.input_size}</td>
                          <td className="px-4 py-2.5 font-mono text-xs text-[#1D4ED8]">{row.big_o_average}</td>
                          <td className="px-4 py-2.5 text-right font-mono tabular-nums">{row.comparisons}</td>
                          <td className="px-4 py-2.5 text-right font-mono tabular-nums">{row.swaps}</td>
                          <td className="px-4 py-2.5 text-right font-mono tabular-nums">
                            {row.execution_time_ms}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </div>
      )}

      {/* TAB 3: DATA STRUCTURES INSPECTOR */}
      {activeTab === 'structures' && (
        <div className="space-y-5">
          <section className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <div>
                <label htmlFor="struct-type" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                  Data Structure
                </label>
                <select
                  id="struct-type"
                  value={structureName}
                  onChange={(e) => setStructureName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                >
                  <option value="singly_linked_list">Singly Linked List</option>
                  <option value="doubly_linked_list">Doubly Linked List</option>
                  <option value="circular_linked_list">Circular Linked List</option>
                  <option value="stack">Array Stack (LIFO)</option>
                  <option value="queue">Circular Array Queue (FIFO)</option>
                  <option value="hash_table">Hash Table</option>
                  <option value="bst">Binary Search Tree (BST)</option>
                  <option value="avl">Self-Balancing AVL Tree</option>
                  <option value="graph">Course Prerequisite Graph (DAG)</option>
                </select>
              </div>

              <div>
                <label htmlFor="struct-size" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                  Sample Size ({structSize})
                </label>
                <input
                  id="struct-size"
                  type="range"
                  min={4}
                  max={24}
                  value={structSize}
                  onChange={(e) => setStructSize(Number(e.target.value))}
                  className="mt-2.5 w-full accent-[#1D4ED8]"
                />
              </div>

              {structureName === 'hash_table' && (
                <div>
                  <label htmlFor="hash-strategy" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                    Collision Strategy
                  </label>
                  <select
                    id="hash-strategy"
                    value={hashStrategy}
                    onChange={(e) => setHashStrategy(e.target.value as 'chaining' | 'open_addressing')}
                    className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  >
                    <option value="chaining">Separate Chaining</option>
                    <option value="open_addressing">Open Addressing (Linear Probing)</option>
                  </select>
                </div>
              )}

              {(structureName === 'bst' || structureName === 'avl') && (
                <>
                  <div>
                    <label htmlFor="range-low" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      CGPA Range Min
                    </label>
                    <input
                      id="range-low"
                      type="number"
                      step="0.1"
                      min="0"
                      max="4"
                      value={rangeLow}
                      onChange={(e) => setRangeLow(Number(e.target.value))}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm tabular-nums dark:border-slate-700 dark:bg-slate-800"
                    />
                  </div>
                  <div>
                    <label htmlFor="range-high" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
                      CGPA Range Max
                    </label>
                    <input
                      id="range-high"
                      type="number"
                      step="0.1"
                      min="0"
                      max="4"
                      value={rangeHigh}
                      onChange={(e) => setRangeHigh(Number(e.target.value))}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm tabular-nums dark:border-slate-700 dark:bg-slate-800"
                    />
                  </div>
                </>
              )}

              <div className="flex items-end">
                <button
                  type="button"
                  onClick={() => void runStructure()}
                  disabled={structLoading}
                  className="w-full rounded-lg bg-[#0D9488] px-4 py-2 text-sm font-medium text-white hover:bg-[#0F766E] disabled:opacity-60 whitespace-nowrap"
                >
                  {structLoading ? 'Inspecting...' : 'Inspect Structure'}
                </button>
              </div>
            </div>
          </section>

          {structLoading ? (
            <TableSkeleton rows={5} cols={4} />
          ) : !structResult ? (
            <EmptyState
              title="Select a data structure"
              description="Inspect live nodes, hash buckets, tree balance, or prerequisite DAG traversals."
            />
          ) : (
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-3 dark:border-slate-800">
                <div>
                  <h3 className="text-sm font-semibold capitalize text-slate-900 dark:text-slate-100">
                    {structResult.structure.replace(/_/g, ' ')}
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {Object.entries(structResult.theoretical_complexity)
                      .map(([k, v]) => `${k}: ${v}`)
                      .join(' · ')}
                  </p>
                </div>
                <div className="flex flex-wrap gap-4 text-xs">
                  {Object.entries(structResult.summary).map(([k, v]) => {
                    if (Array.isArray(v) || (typeof v === 'object' && v !== null)) return null;
                    return (
                      <div key={k}>
                        <span className="text-slate-500">{k.replace(/_/g, ' ')}: </span>
                        <span className="font-mono font-semibold text-[#1D4ED8]">{String(v)}</span>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Render structure-specific visual */}
              {structResult.structure === 'hash_table' && Array.isArray(structResult.visualization) && (
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 md:grid-cols-8">
                  {(structResult.visualization as Array<{ index: number; keys: string[] }>).map((b) => (
                    <div
                      key={b.index}
                      className={`rounded-lg border p-2 text-xs ${
                        b.keys.length > 0
                          ? 'border-[#1D4ED8]/40 bg-[#1D4ED8]/5 dark:bg-[#1D4ED8]/15'
                          : 'border-slate-200 bg-slate-50 dark:border-slate-800 dark:bg-slate-800/40'
                      }`}
                    >
                      <div className="font-mono text-[10px] text-slate-500">Bucket {b.index}</div>
                      <div className="mt-1 space-y-0.5 font-mono text-[11px] font-medium">
                        {b.keys.length === 0 ? (
                          <span className="text-slate-400">empty</span>
                        ) : (
                          b.keys.map((k, idx) => <div key={`${b.index}-${idx}`}>{k}</div>)
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {(structResult.structure === 'bst' || structResult.structure === 'avl') && (
                <div className="space-y-4">
                  <div className="overflow-x-auto rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950/50">
                    <TreeBranch
                      node={(structResult.visualization as { tree: TreeNodeView | null }).tree}
                    />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold text-slate-600 dark:text-slate-400">
                      Range Query Matches ({rangeLow.toFixed(1)} to {rangeHigh.toFixed(1)})
                    </h4>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {(
                        (structResult.visualization as { range_matches?: DsaLabStudentItem[] })
                          .range_matches || []
                      ).map((stu) => (
                        <div
                          key={stu.student_code}
                          className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs dark:border-slate-700"
                        >
                          <span className="font-mono font-semibold text-[#1D4ED8]">{stu.student_code}</span> ·{' '}
                          {stu.full_name} · <span className="font-mono">{stu.cgpa.toFixed(2)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {structResult.structure === 'graph' && (
                <div className="space-y-4 text-xs">
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                    <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
                      <div className="font-semibold text-slate-700 dark:text-slate-200">
                        Topological Order (Kahn)
                      </div>
                      <div className="mt-1.5 font-mono text-[#0D9488]">
                        {((structResult.summary.topological_order as string[]) || []).join(' → ') ||
                          'Cycle detected'}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
                      <div className="font-semibold text-slate-700 dark:text-slate-200">BFS Traversal</div>
                      <div className="mt-1.5 font-mono text-[#1D4ED8]">
                        {((structResult.summary.bfs_from_root as string[]) || []).join(' → ')}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
                      <div className="font-semibold text-slate-700 dark:text-slate-200">DFS Traversal</div>
                      <div className="mt-1.5 font-mono text-slate-700 dark:text-slate-300">
                        {((structResult.summary.dfs_from_root as string[]) || []).join(' → ')}
                      </div>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {(
                      (structResult.visualization as { edges?: Array<{ source: string; target: string }> })
                        .edges || []
                    ).map((edge, idx) => (
                      <div
                        key={`${edge.source}-${edge.target}-${idx}`}
                        className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 font-mono dark:border-slate-800"
                      >
                        <span className="font-semibold text-[#0F2547] dark:text-slate-100">
                          {edge.source}
                        </span>
                        <ArrowRight className="h-3.5 w-3.5 text-[#0D9488]" aria-hidden="true" />
                        <span className="font-semibold text-[#1D4ED8]">{edge.target}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {(structResult.structure === 'singly_linked_list' ||
                structResult.structure === 'stack' ||
                structResult.structure === 'queue') &&
                Array.isArray(structResult.visualization) && (
                  <div className="flex flex-wrap items-center gap-2">
                    {(structResult.visualization as DsaLabStudentItem[]).map((item, idx) => (
                      <React.Fragment key={`${item.student_code}-${idx}`}>
                        <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800">
                          <div className="font-mono font-semibold text-[#1D4ED8]">{item.student_code}</div>
                          <div className="text-slate-600 dark:text-slate-300">{item.full_name}</div>
                        </div>
                        {idx < (structResult.visualization as DsaLabStudentItem[]).length - 1 && (
                          <ArrowRight className="h-4 w-4 text-slate-400" aria-hidden="true" />
                        )}
                      </React.Fragment>
                    ))}
                  </div>
                )}

              {structResult.structure === 'doubly_linked_list' && (
                <div className="space-y-3 text-xs">
                  <div>
                    <div className="font-semibold text-slate-600 dark:text-slate-400">Forward Traversal</div>
                    <div className="mt-1.5 flex flex-wrap items-center gap-2 font-mono">
                      {(
                        (structResult.visualization as { forward?: DsaLabStudentItem[] }).forward || []
                      ).map((item) => (
                        <span
                          key={item.student_code}
                          className="rounded border border-slate-200 px-2 py-1 dark:border-slate-700"
                        >
                          {item.student_code}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <div className="font-semibold text-slate-600 dark:text-slate-400">Backward Traversal</div>
                    <div className="mt-1.5 flex flex-wrap items-center gap-2 font-mono">
                      {(
                        (structResult.visualization as { backward?: DsaLabStudentItem[] }).backward || []
                      ).map((item) => (
                        <span
                          key={item.student_code}
                          className="rounded border border-[#0D9488]/40 px-2 py-1 text-[#0D9488]"
                        >
                          {item.student_code}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {structResult.structure === 'circular_linked_list' && (
                <div className="space-y-3 text-xs">
                  <div>
                    <div className="font-semibold text-slate-600 dark:text-slate-400">Circular Ring Nodes</div>
                    <div className="mt-1.5 flex flex-wrap items-center gap-2 font-mono">
                      {((structResult.visualization as { ring?: string[] }).ring || []).map((sec) => (
                        <span
                          key={sec}
                          className="rounded-lg border border-[#1D4ED8]/40 bg-[#1D4ED8]/5 px-2.5 py-1 font-semibold text-[#1D4ED8]"
                        >
                          {sec}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <div className="font-semibold text-slate-600 dark:text-slate-400">
                      Round-Robin Rotation Schedule (8 Turns)
                    </div>
                    <div className="mt-1.5 font-mono text-slate-700 dark:text-slate-300">
                      {(
                        (structResult.visualization as { rotation_schedule?: string[] }).rotation_schedule ||
                        []
                      ).join(' → ')}
                    </div>
                  </div>
                </div>
              )}
            </section>
          )}
        </div>
      )}
    </div>
  );
}
