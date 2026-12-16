import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Cpu, Loader2, UploadCloud } from 'lucide-react';
import { scanService } from '@/services/scanService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { ImageDropzone } from '@/components/upload/ImageDropzone';
import { UploadedScanCard } from '@/components/upload/UploadedScanCard';
import {
  ALLOWED_IMAGE_EXTENSIONS,
  ALLOWED_IMAGE_MIME_TYPES,
  EWASTE_IMAGE_CATEGORIES,
  MAX_IMAGE_UPLOAD_BYTES,
  MAX_IMAGE_UPLOAD_MB,
} from '@/utils/constants';

export function UploadImagePage() {
  const [stagedFiles, setStagedFiles] = useState([]);
  const [deviceName, setDeviceName] = useState('');
  const [category, setCategory] = useState(EWASTE_IMAGE_CATEGORIES[2]); // Motherboards
  const [validationError, setValidationError] = useState('');
  const [uploadError, setUploadError] = useState('');
  const [uploadSuccess, setUploadSuccess] = useState('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);

  const [uploadedScans, setUploadedScans] = useState([]);
  const [loadingScans, setLoadingScans] = useState(true);
  const [analyzingMap, setAnalyzingMap] = useState({});
  const [analysisResults, setAnalysisResults] = useState({});
  const [aiStatus, setAiStatus] = useState(null);

  const loadInitialState = useCallback(async () => {
    try {
      const [scans, aiInfo] = await Promise.all([
        scanService.listScans({ limit: 15 }),
        scanService.getAiStatus().catch(() => null),
      ]);
      setUploadedScans(scans);
      setAiStatus(aiInfo);
    } catch (err) {
      setUploadError(err.message || 'Unable to load uploaded scans.');
    } finally {
      setLoadingScans(false);
    }
  }, []);

  useEffect(() => {
    loadInitialState();
  }, [loadInitialState]);

  // Revoke any remaining preview URLs on unmount
  useEffect(() => {
    return () => {
      stagedFiles.forEach((item) => URL.revokeObjectURL(item.previewUrl));
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const validateAndStageFiles = (incomingFiles) => {
    setValidationError('');
    setUploadSuccess('');
    const rejected = [];
    const accepted = [];

    incomingFiles.forEach((file) => {
      const ext = `.${(file.name.split('.').pop() || '').toLowerCase()}`;
      const validExt = ALLOWED_IMAGE_EXTENSIONS.includes(ext);
      const validMime = !file.type || ALLOWED_IMAGE_MIME_TYPES.includes(file.type.toLowerCase());

      if (!validExt || !validMime) {
        rejected.push(`"${file.name}" has unsupported format (only JPG, JPEG, PNG, WEBP allowed).`);
        return;
      }
      if (file.size <= 0) {
        rejected.push(`"${file.name}" is empty (0 bytes).`);
        return;
      }
      if (file.size > MAX_IMAGE_UPLOAD_BYTES) {
        rejected.push(`"${file.name}" exceeds the ${MAX_IMAGE_UPLOAD_MB} MB limit.`);
        return;
      }

      accepted.push({
        localId: `${file.name}-${file.size}-${Date.now()}-${Math.random().toString(36).slice(2)}`,
        file,
        previewUrl: URL.createObjectURL(file),
      });
    });

    if (rejected.length > 0) {
      setValidationError(rejected.join(' '));
    }
    if (accepted.length > 0) {
      setStagedFiles((prev) => [...prev, ...accepted].slice(0, 10));
    }
  };

  const handleRemoveStaged = (localId) => {
    setStagedFiles((prev) => {
      const target = prev.find((i) => i.localId === localId);
      if (target) URL.revokeObjectURL(target.previewUrl);
      return prev.filter((i) => i.localId !== localId);
    });
  };

  const handleClearStaged = () => {
    stagedFiles.forEach((item) => URL.revokeObjectURL(item.previewUrl));
    setStagedFiles([]);
    setValidationError('');
  };

  const handleUploadOnly = async () => {
    if (stagedFiles.length === 0) return [];
    setUploadError('');
    setUploadSuccess('');
    setIsUploading(true);
    setUploadProgress(0);

    try {
      let createdScans = [];
      if (stagedFiles.length === 1) {
        const single = await scanService.uploadScan(
          stagedFiles[0].file,
          { boardName: deviceName.trim(), boardType: category },
          setUploadProgress
        );
        createdScans = [single];
      } else {
        createdScans = await scanService.uploadScanBatch(
          stagedFiles.map((item) => item.file),
          category,
          setUploadProgress
        );
      }

      handleClearStaged();
      setDeviceName('');
      setUploadSuccess(
        `Uploaded ${createdScans.length} image(s) securely to MongoDB. Click "Analyze Image" to run AI inspection.`
      );
      await loadInitialState();
      return createdScans;
    } catch (err) {
      setUploadError(err.message || 'Upload failed.');
      return [];
    } finally {
      setIsUploading(false);
    }
  };

  const handleAnalyzeScan = async (scanId) => {
    setUploadError('');
    setAnalyzingMap((prev) => ({ ...prev, [scanId]: true }));
    try {
      const result = await scanService.analyzeScan(scanId);
      setAnalysisResults((prev) => ({ ...prev, [scanId]: result }));
      await loadInitialState();
    } catch (err) {
      setUploadError(err.message || 'Analysis request failed.');
    } finally {
      setAnalyzingMap((prev) => ({ ...prev, [scanId]: false }));
    }
  };

  const handleUploadAndAnalyze = async (e) => {
    e.preventDefault();
    const created = await handleUploadOnly();
    for (const scan of created) {
      await handleAnalyzeScan(scan.id);
    }
  };

  const handleDeleteScan = async (scanId) => {
    setUploadError('');
    try {
      await scanService.deleteScan(scanId);
      setUploadedScans((prev) => prev.filter((item) => item.id !== scanId));
    } catch (err) {
      setUploadError(err.message || 'Unable to delete scan.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & AI Engine Status Pill */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1F2937]">Upload E-Waste Image</h1>
          <p className="mt-1 text-sm text-slate-500">
            Upload JPG, JPEG, PNG, or WEBP images of electronics for validation, secure storage, and AI inspection.
          </p>
        </div>

        {aiStatus && (
          <Badge variant="light" tone={aiStatus.ai_available ? 'success' : 'warning'}>
            <Cpu className="h-3.5 w-3.5" />
            {aiStatus.ai_available
              ? `${aiStatus.model_name || 'AI Model'} Ready`
              : 'AI Weights Not Loaded'}
          </Badge>
        )}
      </div>

      {aiStatus && !aiStatus.ai_available && (
        <AlertBanner
          variant="light"
          tone="warning"
          title="AI Inference Weights Not Loaded"
          message={
            aiStatus.unavailable_reason ||
            'You can still upload, validate, and store images securely. When Analyze Image is clicked without loaded weights, status is recorded honestly without fake detections.'
          }
        />
      )}

      {validationError && <AlertBanner variant="light" tone="error" title="File Validation Error" message={validationError} />}
      {uploadError && <AlertBanner variant="light" tone="error" title="Upload / Analysis Error" message={uploadError} />}
      {uploadSuccess && <AlertBanner variant="light" tone="success" title="Upload Complete" message={uploadSuccess} />}

      {/* Upload & Staging Card */}
      <Card
        variant="light"
        title="1. Select Category & Stage Images"
        subtitle="Drag & drop or browse up to 10 images per batch"
      >
        <form onSubmit={handleUploadAndAnalyze} className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="ewaste-category" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                E-Waste Image Category
              </label>
              <select
                id="ewaste-category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                disabled={isUploading}
                className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              >
                {EWASTE_IMAGE_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="ewaste-device-name" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Device / Board Label (Single Upload Optional)
              </label>
              <input
                id="ewaste-device-name"
                type="text"
                value={deviceName}
                onChange={(e) => setDeviceName(e.target.value)}
                disabled={isUploading || stagedFiles.length > 1}
                placeholder={
                  stagedFiles.length > 1
                    ? 'Batch uploads use each image filename'
                    : 'e.g., ASUS Prime Z490 Motherboard'
                }
                className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none disabled:opacity-60"
              />
            </div>
          </div>

          <ImageDropzone
            stagedFiles={stagedFiles}
            onFilesAdded={validateAndStageFiles}
            onRemoveFile={handleRemoveStaged}
            onClearAll={handleClearStaged}
            disabled={isUploading}
          />

          {/* Live Upload Progress Bar */}
          {isUploading && (
            <div className="space-y-1.5 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
              <div className="flex items-center justify-between text-xs font-semibold text-[#14532D]">
                <span className="inline-flex items-center gap-2">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-[#10B981]" />
                  Uploading and validating image(s)...
                </span>
                <span className="font-mono">{uploadProgress}%</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-emerald-100">
                <div
                  className="h-full rounded-full bg-[#10B981] transition-all duration-200"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button
              type="button"
              variant="brandOutline"
              size="lg"
              icon={UploadCloud}
              isLoading={isUploading}
              disabled={stagedFiles.length === 0 || isUploading}
              onClick={handleUploadOnly}
            >
              Upload {stagedFiles.length > 1 ? `${stagedFiles.length} Images` : 'Image'}
            </Button>

            <Button
              type="submit"
              variant="brand"
              size="lg"
              icon={CheckCircle2}
              isLoading={isUploading}
              disabled={stagedFiles.length === 0 || isUploading}
            >
              Upload &amp; Analyze Image
            </Button>
          </div>
        </form>
      </Card>

      {/* Uploaded Images & Analysis Status */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-[#1F2937]">2. Uploaded Images &amp; Analysis Status</h2>
            <p className="text-xs text-slate-500">
              Securely stored under your account in MongoDB with authenticated image streaming.
            </p>
          </div>
          <Badge variant="light" tone="neutral">
            {uploadedScans.length} Stored Scan(s)
          </Badge>
        </div>

        {loadingScans ? (
          <Card variant="light">
            <div className="flex items-center justify-center py-10 text-sm text-slate-500">
              <Loader2 className="mr-2 h-5 w-5 animate-spin text-[#10B981]" />
              Loading your uploaded images...
            </div>
          </Card>
        ) : uploadedScans.length === 0 ? (
          <Card variant="light">
            <div className="py-10 text-center text-sm text-slate-500">
              No e-waste images uploaded yet. Use the dropzone above to upload your first image.
            </div>
          </Card>
        ) : (
          <div className="space-y-4">
            {uploadedScans.map((scan) => (
              <UploadedScanCard
                key={scan.id}
                scan={scan}
                analysisResult={analysisResults[scan.id]}
                isAnalyzing={Boolean(analyzingMap[scan.id])}
                onAnalyze={handleAnalyzeScan}
                onDelete={handleDeleteScan}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
