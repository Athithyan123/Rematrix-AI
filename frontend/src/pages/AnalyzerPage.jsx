import { useState } from 'react';
import { FileImage, Play, UploadCloud } from 'lucide-react';
import { scanService } from '@/services/scanService';
import { useAsync } from '@/hooks/useAsync';
import { Card } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { AlertBanner } from '@/components/common/AlertBanner';
import { formatFileSize } from '@/utils/formatters';

export function AnalyzerPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [boardName, setBoardName] = useState('');
  const [boardType, setBoardType] = useState('Motherboard / Logic PCB');
  const [pipelineResult, setPipelineResult] = useState(null);

  const { error, isLoading, execute } = useAsync(async () => {
    const uploaded = await scanService.uploadScan(selectedFile, { boardName, boardType });
    const analyzed = await scanService.analyzeScan(uploaded.id);
    setPipelineResult(analyzed);
    return analyzed;
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;
    await execute();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-100">PCB Image Analyzer</h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload a printed circuit board image to trigger OpenCV preprocessing, YOLO detection, and reusability scoring.
        </p>
      </div>

      {error && <AlertBanner tone="error" title="Analysis Failed" message={error} />}

      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="1. Upload PCB Scan" subtitle="Accepted formats: PNG, JPG, WEBP" className="lg:col-span-2">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="board-name">
                Board Identifier
              </label>
              <input
                id="board-name"
                type="text"
                value={boardName}
                onChange={(e) => setBoardName(e.target.value)}
                placeholder="e.g., Dell OptiPlex Mainboard #14"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="board-type">
                PCB Category
              </label>
              <select
                id="board-type"
                value={boardType}
                onChange={(e) => setBoardType(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              >
                <option>Motherboard / Logic PCB</option>
                <option>Power Supply (SMPS)</option>
                <option>Embedded IoT Controller</option>
                <option>Graphics / Add-in Card</option>
              </select>
            </div>

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-700 bg-slate-950/60 p-6 text-center transition-colors hover:border-emerald-500/60">
              <UploadCloud className="h-8 w-8 text-emerald-400" />
              <span className="mt-2 text-sm font-medium text-slate-200">
                {selectedFile ? selectedFile.name : 'Choose PCB image file'}
              </span>
              <span className="mt-1 text-xs text-slate-400">
                {selectedFile ? formatFileSize(selectedFile.size) : 'High-resolution top-down capture recommended'}
              </span>
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                className="hidden"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              />
            </label>

            <Button type="submit" icon={Play} isLoading={isLoading} disabled={!selectedFile} className="w-full">
              Run AI Inspection Pipeline
            </Button>
          </form>
        </Card>

        <Card
          title="2. Pipeline Execution & Detections"
          subtitle="Structured output from backend FastAPI + AI engine"
          className="lg:col-span-3"
        >
          {!pipelineResult ? (
            <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 py-16 text-center">
              <FileImage className="h-10 w-10 text-slate-600" />
              <p className="mt-3 text-sm font-medium text-slate-300">No scan analyzed in this session</p>
              <p className="mt-1 max-w-md text-xs text-slate-400">
                Upload a board image and click Run AI Inspection Pipeline to store the scan in MongoDB and run YOLO +
                PyTorch + Scikit-learn inference.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge tone="success">Status: {pipelineResult.status}</Badge>
                <span className="font-mono text-xs text-slate-400">Scan ID: {pipelineResult.scan_id}</span>
              </div>
              <pre className="max-h-80 overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-4 font-mono text-xs text-emerald-300">
                {JSON.stringify(pipelineResult, null, 2)}
              </pre>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
