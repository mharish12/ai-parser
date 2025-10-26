import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import axios from 'axios';
import {
  ArrowLeft,
  FileText,
  Download,
  MessageSquare,
  Clock,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Eye,
  EyeOff,
} from 'lucide-react';

const DocumentViewer = () => {
  const { id } = useParams();
  const [document, setDocument] = useState(null);
  const [summary, setSummary] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showSummary, setShowSummary] = useState(false);
  const [summaryLoading, setSummaryLoading] = useState(false);

  useEffect(() => {
    fetchDocument();
  }, [id]);

  const fetchDocument = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`/api/documents/${id}`);
      setDocument(response.data);
    } catch (error) {
      console.error('Failed to fetch document:', error);
      setError('Failed to load document');
    } finally {
      setLoading(false);
    }
  };

  const fetchSummary = async () => {
    try {
      setSummaryLoading(true);
      const response = await axios.get(`/api/documents/${id}/summary`);
      setSummary(response.data.summary);
      setShowSummary(true);
    } catch (error) {
      console.error('Failed to fetch summary:', error);
      setError('Failed to load summary');
    } finally {
      setSummaryLoading(false);
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'processing':
        return <Clock className="h-5 w-5 text-blue-500 animate-pulse" />;
      case 'failed':
        return <XCircle className="h-5 w-5 text-red-500" />;
      default:
        return <Clock className="h-5 w-5 text-yellow-500" />;
    }
  };

  const getStatusClass = (status) => {
    switch (status) {
      case 'completed':
        return 'status-completed';
      case 'processing':
        return 'status-processing';
      case 'failed':
        return 'status-failed';
      default:
        return 'status-pending';
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-center h-64">
          <div className="loading-spinner"></div>
        </div>
      </div>
    );
  }

  if (error || !document) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center">
          <XCircle className="mx-auto h-12 w-12 text-red-500" />
          <h3 className="mt-2 text-lg font-medium text-gray-900">Error</h3>
          <p className="mt-1 text-sm text-gray-500">
            {error || 'Document not found'}
          </p>
          <div className="mt-6">
            <Link to="/" className="btn-primary">
              Back to Documents
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center space-x-4 mb-4">
          <Link
            to="/"
            className="flex items-center space-x-2 text-gray-600 hover:text-gray-900"
          >
            <ArrowLeft className="h-5 w-5" />
            <span>Back to Documents</span>
          </Link>
        </div>

        <div className="flex items-start justify-between">
          <div className="flex items-start space-x-4">
            <FileText className="h-12 w-12 text-blue-500" />
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                {document.title || document.original_filename}
              </h1>
              <p className="text-gray-600">{document.original_filename}</p>
            </div>
          </div>

          <div
            className={`${getStatusClass(
              document.processing_status
            )} flex items-center space-x-2`}
          >
            {getStatusIcon(document.processing_status)}
            <span className="font-medium capitalize">
              {document.processing_status}
            </span>
          </div>
        </div>
      </div>

      {/* Document Info */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mb-8">
        <div className="lg:col-span-2">
          <div className="card">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              Document Information
            </h2>
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-medium text-gray-500">
                    File Type
                  </label>
                  <p className="text-sm text-gray-900">
                    {document.file_type.toUpperCase()}
                  </p>
                </div>
                <div>
                  <label className="text-sm font-medium text-gray-500">
                    File Size
                  </label>
                  <p className="text-sm text-gray-900">
                    {formatFileSize(document.file_size)}
                  </p>
                </div>
                <div>
                  <label className="text-sm font-medium text-gray-500">
                    Pages
                  </label>
                  <p className="text-sm text-gray-900">
                    {document.page_count || 'N/A'}
                  </p>
                </div>
                <div>
                  <label className="text-sm font-medium text-gray-500">
                    Author
                  </label>
                  <p className="text-sm text-gray-900">
                    {document.author || 'Unknown'}
                  </p>
                </div>
              </div>

              <div>
                <label className="text-sm font-medium text-gray-500">
                  Uploaded
                </label>
                <p className="text-sm text-gray-900">
                  {formatDate(document.created_at)}
                </p>
              </div>

              {document.processed_at && (
                <div>
                  <label className="text-sm font-medium text-gray-500">
                    Processed
                  </label>
                  <p className="text-sm text-gray-900">
                    {formatDate(document.processed_at)}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="space-y-6">
          {/* Actions */}
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Actions
            </h3>
            <div className="space-y-3">
              {document.is_processed && (
                <Link
                  to={`/chat?document=${id}`}
                  className="w-full btn-primary flex items-center justify-center space-x-2"
                >
                  <MessageSquare className="h-5 w-5" />
                  <span>Ask Questions</span>
                </Link>
              )}

              <button
                onClick={fetchSummary}
                disabled={!document.is_processed || summaryLoading}
                className="w-full btn-secondary flex items-center justify-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {summaryLoading ? (
                  <div className="loading-spinner"></div>
                ) : (
                  <>
                    {showSummary ? (
                      <EyeOff className="h-5 w-5" />
                    ) : (
                      <Eye className="h-5 w-5" />
                    )}
                    <span>{showSummary ? 'Hide Summary' : 'View Summary'}</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Processing Status */}
          {!document.is_processed && (
            <div className="card">
              <div className="flex items-start space-x-3">
                <AlertTriangle className="h-5 w-5 text-yellow-500 mt-0.5" />
                <div>
                  <h3 className="text-sm font-medium text-gray-900">
                    Processing in Progress
                  </h3>
                  <p className="text-sm text-gray-500 mt-1">
                    Your document is being processed. This may take a few
                    minutes depending on the file size.
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Summary */}
      {showSummary && summary && (
        <div className="card mb-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Document Summary
          </h2>
          <div className="prose max-w-none">
            <p className="text-gray-700 leading-relaxed">{summary}</p>
          </div>
        </div>
      )}

      {/* Error Message */}
      {document.processing_status === 'failed' && document.error_message && (
        <div className="card bg-red-50 border-red-200">
          <div className="flex items-start space-x-3">
            <XCircle className="h-5 w-5 text-red-500 mt-0.5" />
            <div>
              <h3 className="text-sm font-medium text-red-900">
                Processing Failed
              </h3>
              <p className="text-sm text-red-700 mt-1">
                {document.error_message}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DocumentViewer;
