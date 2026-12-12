import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Truck, XCircle } from 'lucide-react';
import { customerService } from '@/services/customerService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ROUTES } from '@/utils/constants';
import { formatDateTime } from '@/utils/formatters';

export function MyCollectionsPage() {
  const [collections, setCollections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadCollections = useCallback(async () => {
    try {
      const data = await customerService.listCollections();
      setCollections(data);
      setError('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCollections();
  }, [loadCollections]);

  const handleCancel = async (id) => {
    try {
      await customerService.cancelCollection(id);
      await loadCollections();
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <LoadingSpinner label="Loading your e-waste collection requests..." />;

  const columns = [
    { key: 'device_name', label: 'Device Name' },
    { key: 'ewaste_category', label: 'Category' },
    { key: 'quantity', label: 'Qty' },
    {
      key: 'estimated_weight_kg',
      label: 'Weight',
      render: (row) => <span>{row.estimated_weight_kg} kg</span>,
    },
    {
      key: 'status',
      label: 'Status',
      render: (row) => (
        <Badge
          variant="light"
          tone={
            row.status === 'COMPLETED'
              ? 'success'
              : row.status === 'CANCELLED'
                ? 'danger'
                : 'warning'
          }
        >
          {row.status}
        </Badge>
      ),
    },
    {
      key: 'created_at',
      label: 'Requested On',
      render: (row) => <span className="text-xs text-slate-500">{formatDateTime(row.created_at)}</span>,
    },
    {
      key: 'actions',
      label: 'Action',
      render: (row) =>
        row.status === 'PENDING' ? (
          <Button variant="danger" size="sm" icon={XCircle} onClick={() => handleCancel(row.id)}>
            Cancel
          </Button>
        ) : (
          <span className="text-xs text-slate-400">—</span>
        ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1F2937]">My Collection Requests</h1>
          <p className="mt-1 text-sm text-slate-500">
            Track pickup requests submitted from your customer account.
          </p>
        </div>
        <Link to={ROUTES.CUSTOMER_PICKUP}>
          <Button variant="brand" icon={Truck}>
            New Pickup Request
          </Button>
        </Link>
      </div>

      {error && <AlertBanner variant="light" tone="error" message={error} />}

      <Card variant="light" title="Collection History" subtitle="Customer-scoped pickup requests from MongoDB">
        <DataTable
          variant="light"
          columns={columns}
          data={collections}
          emptyMessage="You have not submitted any collection requests yet."
        />
      </Card>
    </div>
  );
}
