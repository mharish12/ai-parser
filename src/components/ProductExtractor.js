import React, { useState, useRef } from 'react';
import { useAuth } from '../contexts/AuthContext';

const ProductExtractor = () => {
  const { token } = useAuth();
  const [files, setFiles] = useState([]);
  const [chatMessages, setChatMessages] = useState(['']);
  const [sessionName, setSessionName] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [extractionSession, setExtractionSession] = useState(null);
  const [products, setProducts] = useState([]);
  const [loadingProducts, setLoadingProducts] = useState(false);
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const selectedFiles = Array.from(e.target.files);
    setFiles(selectedFiles);
  };

  const addChatMessage = () => {
    setChatMessages([...chatMessages, '']);
  };

  const updateChatMessage = (index, value) => {
    const updated = [...chatMessages];
    updated[index] = value;
    setChatMessages(updated);
  };

  const removeChatMessage = (index) => {
    if (chatMessages.length > 1) {
      const updated = chatMessages.filter((_, i) => i !== index);
      setChatMessages(updated);
    }
  };

  const handleExtractProducts = async () => {
    if (files.length === 0 && chatMessages.every((msg) => !msg.trim())) {
      alert('Please upload files or enter chat messages');
      return;
    }

    setIsUploading(true);
    try {
      const formData = new FormData();

      // Add files
      files.forEach((file) => {
        formData.append('files', file);
      });

      // Add chat messages
      formData.append(
        'chat_messages',
        JSON.stringify(chatMessages.filter((msg) => msg.trim()))
      );
      formData.append(
        'session_name',
        sessionName || 'Product Extraction Session'
      );

      const response = await fetch('/api/products/extract', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Failed to extract products');
      }

      const result = await response.json();
      setExtractionSession(result);

      // Poll for completion
      pollExtractionStatus(result.id);
    } catch (error) {
      console.error('Error extracting products:', error);
      alert('Error extracting products: ' + error.message);
    } finally {
      setIsUploading(false);
    }
  };

  const pollExtractionStatus = async (sessionId) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await fetch(`/api/products/sessions/${sessionId}`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.ok) {
          const session = await response.json();
          setExtractionSession(session);

          if (session.extraction_status === 'completed') {
            clearInterval(pollInterval);
            loadSessionProducts(sessionId);
          } else if (session.extraction_status === 'failed') {
            clearInterval(pollInterval);
            alert('Product extraction failed');
          }
        }
      } catch (error) {
        console.error('Error polling status:', error);
        clearInterval(pollInterval);
      }
    }, 2000);
  };

  const loadSessionProducts = async (sessionId) => {
    setLoadingProducts(true);
    try {
      const response = await fetch(
        `/api/products/sessions/${sessionId}/products`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.ok) {
        const productsData = await response.json();
        setProducts(productsData);
      }
    } catch (error) {
      console.error('Error loading products:', error);
    } finally {
      setLoadingProducts(false);
    }
  };

  const resetForm = () => {
    setFiles([]);
    setChatMessages(['']);
    setSessionName('');
    setExtractionSession(null);
    setProducts([]);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-6">
          Product Extraction
        </h2>

        {/* File Upload Section */}
        <div className="mb-8">
          <h3 className="text-lg font-semibold text-gray-700 mb-4">
            Upload Files
          </h3>
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-6">
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".pdf,.docx,.doc,.txt,.png,.jpg,.jpeg"
              onChange={handleFileChange}
              className="mb-4"
            />
            {files.length > 0 && (
              <div className="mt-4">
                <h4 className="font-medium text-gray-700 mb-2">
                  Selected Files:
                </h4>
                <ul className="list-disc list-inside text-sm text-gray-600">
                  {files.map((file, index) => (
                    <li key={index}>{file.name}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>

        {/* Chat Messages Section */}
        <div className="mb-8">
          <h3 className="text-lg font-semibold text-gray-700 mb-4">
            Chat Messages
          </h3>
          {chatMessages.map((message, index) => (
            <div key={index} className="flex gap-2 mb-2">
              <textarea
                value={message}
                onChange={(e) => updateChatMessage(index, e.target.value)}
                placeholder="Enter chat message or product description..."
                className="flex-1 p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                rows="2"
              />
              {chatMessages.length > 1 && (
                <button
                  onClick={() => removeChatMessage(index)}
                  className="px-3 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600"
                >
                  Remove
                </button>
              )}
            </div>
          ))}
          <button
            onClick={addChatMessage}
            className="px-4 py-2 bg-gray-500 text-white rounded-lg hover:bg-gray-600"
          >
            Add Message
          </button>
        </div>

        {/* Session Name */}
        <div className="mb-8">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Session Name (Optional)
          </label>
          <input
            type="text"
            value={sessionName}
            onChange={(e) => setSessionName(e.target.value)}
            placeholder="Enter session name..."
            className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>

        {/* Action Buttons */}
        <div className="flex gap-4 mb-8">
          <button
            onClick={handleExtractProducts}
            disabled={
              isUploading ||
              (files.length === 0 && chatMessages.every((msg) => !msg.trim()))
            }
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
          >
            {isUploading ? 'Extracting...' : 'Extract Products'}
          </button>
          <button
            onClick={resetForm}
            className="px-6 py-3 bg-gray-500 text-white rounded-lg hover:bg-gray-600"
          >
            Reset
          </button>
        </div>

        {/* Extraction Status */}
        {extractionSession && (
          <div className="mb-8 p-4 bg-gray-50 rounded-lg">
            <h3 className="text-lg font-semibold text-gray-700 mb-2">
              Extraction Status
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <span className="font-medium">Status:</span>
                <span
                  className={`ml-2 px-2 py-1 rounded text-xs ${
                    extractionSession.extraction_status === 'completed'
                      ? 'bg-green-100 text-green-800'
                      : extractionSession.extraction_status === 'processing'
                      ? 'bg-yellow-100 text-yellow-800'
                      : extractionSession.extraction_status === 'failed'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-gray-100 text-gray-800'
                  }`}
                >
                  {extractionSession.extraction_status}
                </span>
              </div>
              <div>
                <span className="font-medium">Files:</span>
                <span className="ml-2">
                  {extractionSession.processed_files}/
                  {extractionSession.total_files}
                </span>
              </div>
              <div>
                <span className="font-medium">Products Found:</span>
                <span className="ml-2">
                  {extractionSession.total_products_found}
                </span>
              </div>
              <div>
                <span className="font-medium">Confidence:</span>
                <span className="ml-2">
                  {(extractionSession.confidence_avg * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Products List */}
        {loadingProducts && (
          <div className="text-center py-8">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            <p className="mt-2 text-gray-600">Loading products...</p>
          </div>
        )}

        {products.length > 0 && (
          <div className="mb-8">
            <h3 className="text-lg font-semibold text-gray-700 mb-4">
              Extracted Products
            </h3>
            <div className="grid gap-4">
              {products.map((product) => (
                <ProductCard key={product.id} product={product} token={token} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const ProductCard = ({ product, token }) => {
  const [isEditing, setIsEditing] = useState(false);
  const [editedProduct, setEditedProduct] = useState({ ...product });

  const handleSave = async () => {
    try {
      const response = await fetch('/api/products/train', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          product_id: product.id,
          corrected_name: editedProduct.name,
          corrected_sku: editedProduct.sku,
          corrected_description: editedProduct.description,
          corrected_price: editedProduct.price,
          corrected_category: editedProduct.category,
          corrected_brand: editedProduct.brand,
          corrected_quantity: editedProduct.quantity,
          corrected_unit: editedProduct.unit,
        }),
      });

      if (response.ok) {
        setIsEditing(false);
        alert('Product updated successfully!');
      } else {
        throw new Error('Failed to update product');
      }
    } catch (error) {
      console.error('Error updating product:', error);
      alert('Error updating product: ' + error.message);
    }
  };

  return (
    <div className="border border-gray-200 rounded-lg p-4">
      <div className="flex justify-between items-start mb-2">
        <h4 className="font-semibold text-gray-800">{product.name}</h4>
        <div className="flex gap-2">
          <span
            className={`px-2 py-1 rounded text-xs ${
              product.confidence_score > 0.8
                ? 'bg-green-100 text-green-800'
                : product.confidence_score > 0.6
                ? 'bg-yellow-100 text-yellow-800'
                : 'bg-red-100 text-red-800'
            }`}
          >
            {(product.confidence_score * 100).toFixed(1)}% confidence
          </span>
          <button
            onClick={() => setIsEditing(!isEditing)}
            className="px-3 py-1 bg-blue-500 text-white rounded text-xs hover:bg-blue-600"
          >
            {isEditing ? 'Cancel' : 'Edit'}
          </button>
        </div>
      </div>

      {isEditing ? (
        <div className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-gray-700">
              Name
            </label>
            <input
              type="text"
              value={editedProduct.name}
              onChange={(e) =>
                setEditedProduct({ ...editedProduct, name: e.target.value })
              }
              className="w-full p-2 border border-gray-300 rounded"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-700">
                SKU
              </label>
              <input
                type="text"
                value={editedProduct.sku || ''}
                onChange={(e) =>
                  setEditedProduct({ ...editedProduct, sku: e.target.value })
                }
                className="w-full p-2 border border-gray-300 rounded"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Price
              </label>
              <input
                type="number"
                step="0.01"
                value={editedProduct.price || ''}
                onChange={(e) =>
                  setEditedProduct({
                    ...editedProduct,
                    price: parseFloat(e.target.value),
                  })
                }
                className="w-full p-2 border border-gray-300 rounded"
              />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">
              Description
            </label>
            <textarea
              value={editedProduct.description || ''}
              onChange={(e) =>
                setEditedProduct({
                  ...editedProduct,
                  description: e.target.value,
                })
              }
              className="w-full p-2 border border-gray-300 rounded"
              rows="2"
            />
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleSave}
              className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700"
            >
              Save
            </button>
            <button
              onClick={() => {
                setEditedProduct({ ...product });
                setIsEditing(false);
              }}
              className="px-4 py-2 bg-gray-500 text-white rounded hover:bg-gray-600"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div className="text-sm text-gray-600 space-y-1">
          {product.sku && (
            <p>
              <span className="font-medium">SKU:</span> {product.sku}
            </p>
          )}
          {product.price && (
            <p>
              <span className="font-medium">Price:</span> ${product.price}
            </p>
          )}
          {product.quantity && (
            <p>
              <span className="font-medium">Quantity:</span> {product.quantity}
            </p>
          )}
          {product.description && (
            <p>
              <span className="font-medium">Description:</span>{' '}
              {product.description}
            </p>
          )}
          <p>
            <span className="font-medium">Method:</span>{' '}
            {product.extraction_method}
          </p>
        </div>
      )}
    </div>
  );
};

export default ProductExtractor;
