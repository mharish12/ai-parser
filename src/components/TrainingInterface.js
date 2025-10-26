import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';

const TrainingInterface = () => {
  const { token } = useAuth();
  const [trainingData, setTrainingData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [filter, setFilter] = useState('all'); // all, verified, pending, rejected

  useEffect(() => {
    loadTrainingData();
  }, [currentPage, filter]);

  const loadTrainingData = async () => {
    setLoading(true);
    try {
      const filterParam =
        filter === 'all'
          ? ''
          : `&is_verified=${
              filter === 'verified' ? 1 : filter === 'rejected' ? -1 : 0
            }`;
      const response = await fetch(
        `/api/products/training-data?page=${currentPage}&page_size=10${filterParam}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.ok) {
        const data = await response.json();
        setTrainingData(data);
        // Calculate total pages (this would come from the API in a real implementation)
        setTotalPages(Math.ceil(data.length / 10));
      }
    } catch (error) {
      console.error('Error loading training data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (trainingId, isVerified) => {
    try {
      const response = await fetch(
        `/api/products/training-data/${trainingId}/verify`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            is_verified: isVerified ? 1 : -1,
          }),
        }
      );

      if (response.ok) {
        loadTrainingData();
        alert(
          `Training data ${isVerified ? 'verified' : 'rejected'} successfully!`
        );
      } else {
        throw new Error('Failed to update training data');
      }
    } catch (error) {
      console.error('Error updating training data:', error);
      alert('Error updating training data: ' + error.message);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 1:
        return 'bg-green-100 text-green-800';
      case -1:
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-yellow-100 text-yellow-800';
    }
  };

  const getStatusText = (status) => {
    switch (status) {
      case 1:
        return 'Verified';
      case -1:
        return 'Rejected';
      default:
        return 'Pending';
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-6">
          Training Data Management
        </h2>

        {/* Filters */}
        <div className="mb-6 flex gap-4">
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          >
            <option value="all">All Data</option>
            <option value="pending">Pending</option>
            <option value="verified">Verified</option>
            <option value="rejected">Rejected</option>
          </select>
          <button
            onClick={loadTrainingData}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            Refresh
          </button>
        </div>

        {/* Training Data List */}
        {loading ? (
          <div className="text-center py-8">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            <p className="mt-2 text-gray-600">Loading training data...</p>
          </div>
        ) : (
          <div className="space-y-4">
            {trainingData.map((item) => (
              <TrainingDataCard
                key={item.id}
                item={item}
                onVerify={handleVerify}
                getStatusColor={getStatusColor}
                getStatusText={getStatusText}
              />
            ))}
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="mt-8 flex justify-center">
            <div className="flex gap-2">
              <button
                onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                disabled={currentPage === 1}
                className="px-3 py-2 border border-gray-300 rounded-lg disabled:bg-gray-100 disabled:cursor-not-allowed"
              >
                Previous
              </button>
              <span className="px-3 py-2 text-gray-600">
                Page {currentPage} of {totalPages}
              </span>
              <button
                onClick={() =>
                  setCurrentPage(Math.min(totalPages, currentPage + 1))
                }
                disabled={currentPage === totalPages}
                className="px-3 py-2 border border-gray-300 rounded-lg disabled:bg-gray-100 disabled:cursor-not-allowed"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const TrainingDataCard = ({
  item,
  onVerify,
  getStatusColor,
  getStatusText,
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="border border-gray-200 rounded-lg p-4">
      <div className="flex justify-between items-start mb-2">
        <div className="flex-1">
          <h4 className="font-semibold text-gray-800 mb-1">
            {item.corrected_name || 'Unnamed Product'}
          </h4>
          <p className="text-sm text-gray-600">
            {item.corrected_sku && `SKU: ${item.corrected_sku}`}
            {item.corrected_price && ` | Price: $${item.corrected_price}`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`px-2 py-1 rounded text-xs ${getStatusColor(
              item.is_verified
            )}`}
          >
            {getStatusText(item.is_verified)}
          </span>
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="px-3 py-1 bg-gray-500 text-white rounded text-xs hover:bg-gray-600"
          >
            {isExpanded ? 'Hide' : 'View'}
          </button>
        </div>
      </div>

      {isExpanded && (
        <div className="mt-4 space-y-4">
          {/* Original Data */}
          <div>
            <h5 className="font-medium text-gray-700 mb-2">
              Original Extraction
            </h5>
            <div className="bg-gray-50 p-3 rounded text-sm">
              <p>
                <span className="font-medium">Raw Text:</span> {item.raw_text}
              </p>
            </div>
          </div>

          {/* Corrected Data */}
          <div>
            <h5 className="font-medium text-gray-700 mb-2">Corrected Data</h5>
            <div className="bg-blue-50 p-3 rounded text-sm space-y-1">
              {item.corrected_name && (
                <p>
                  <span className="font-medium">Name:</span>{' '}
                  {item.corrected_name}
                </p>
              )}
              {item.corrected_sku && (
                <p>
                  <span className="font-medium">SKU:</span> {item.corrected_sku}
                </p>
              )}
              {item.corrected_description && (
                <p>
                  <span className="font-medium">Description:</span>{' '}
                  {item.corrected_description}
                </p>
              )}
              {item.corrected_price && (
                <p>
                  <span className="font-medium">Price:</span> $
                  {item.corrected_price}
                </p>
              )}
              {item.corrected_category && (
                <p>
                  <span className="font-medium">Category:</span>{' '}
                  {item.corrected_category}
                </p>
              )}
              {item.corrected_brand && (
                <p>
                  <span className="font-medium">Brand:</span>{' '}
                  {item.corrected_brand}
                </p>
              )}
              {item.corrected_quantity && (
                <p>
                  <span className="font-medium">Quantity:</span>{' '}
                  {item.corrected_quantity}
                </p>
              )}
              {item.corrected_unit && (
                <p>
                  <span className="font-medium">Unit:</span>{' '}
                  {item.corrected_unit}
                </p>
              )}
            </div>
          </div>

          {/* Verification Notes */}
          {item.verification_notes && (
            <div>
              <h5 className="font-medium text-gray-700 mb-2">
                Verification Notes
              </h5>
              <div className="bg-yellow-50 p-3 rounded text-sm">
                <p>{item.verification_notes}</p>
              </div>
            </div>
          )}

          {/* Action Buttons */}
          {item.is_verified === 0 && (
            <div className="flex gap-2">
              <button
                onClick={() => onVerify(item.id, true)}
                className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
              >
                Verify
              </button>
              <button
                onClick={() => onVerify(item.id, false)}
                className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
              >
                Reject
              </button>
            </div>
          )}

          <div className="text-xs text-gray-500">
            Created: {new Date(item.created_at).toLocaleString()}
          </div>
        </div>
      )}
    </div>
  );
};

export default TrainingInterface;
