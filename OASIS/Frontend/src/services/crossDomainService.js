// src/services/crossDomainService.js
/**
 * Cross-Domain Integration Service
 * Handles API communication with OASIS backend for cross-domain functionality
 */

class CrossDomainService {
  constructor() {
    this.baseURL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
    this.apiPrefix = '/crossdomain';
    this.cache = new Map();
    this.cacheTimeout = 5 * 60 * 1000; // 5 minutes
  }

  /**
   * Make authenticated API request
   */
  async makeRequest(endpoint, options = {}) {
    const url = `${this.baseURL}${this.apiPrefix}${endpoint}`;

    const defaultOptions = {
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token')}`,
      },
    };

    const requestOptions = {
      ...defaultOptions,
      ...options,
      headers: {
        ...defaultOptions.headers,
        ...options.headers,
      },
    };

    try {
      const response = await fetch(url, requestOptions);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error(`API request failed for ${endpoint}:`, error);
      throw error;
    }
  }

  /**
   * Get cached data or fetch from API
   */
  async getCachedData(key, fetchFunction, ttl = this.cacheTimeout) {
    const cached = this.cache.get(key);

    if (cached && Date.now() - cached.timestamp < ttl) {
      return cached.data;
    }

    try {
      const data = await fetchFunction();
      this.cache.set(key, {
        data,
        timestamp: Date.now()
      });
      return data;
    } catch (error) {
      // Return cached data if available, even if expired
      if (cached) {
        console.warn('Using expired cache due to API error:', error);
        return cached.data;
      }
      throw error;
    }
  }

  /**
   * Clear cache for specific pattern or all
   */
  clearCache(pattern = null) {
    if (pattern) {
      for (const key of this.cache.keys()) {
        if (key.includes(pattern)) {
          this.cache.delete(key);
        }
      }
    } else {
      this.cache.clear();
    }
  }

  /**
   * Get cross-domain summary statistics
   */
  async getSummary() {
    return this.getCachedData('summary', async () => {
      const response = await this.makeRequest('/summary');
      return response.data;
    });
  }

  /**
   * Get datasets by domain
   */
  async getDatasetsByDomain(domain, limit = 100, offset = 0) {
    const cacheKey = `datasets_${domain}_${limit}_${offset}`;

    return this.getCachedData(cacheKey, async () => {
      const response = await this.makeRequest(`/datasets/${domain}?limit=${limit}&offset=${offset}`);
      return response.data;
    }, 3 * 60 * 1000); // 3 minutes cache
  }

  /**
   * Get all available domains
   */
  async getDomains() {
    return this.getCachedData('domains', async () => {
      const response = await this.makeRequest('/domains');
      return response.data;
    });
  }

  /**
   * Search by species name
   */
  async searchBySpecies(speciesName) {
    const cacheKey = `species_${speciesName.toLowerCase().replace(/\s+/g, '_')}`;

    return this.getCachedData(cacheKey, async () => {
      const response = await this.makeRequest(`/search/species?name=${encodeURIComponent(speciesName)}`);
      return {
        query: response.query,
        results: response.data.species
      };
    }, 10 * 60 * 1000); // 10 minutes cache for species searches
  }

  /**
   * Search by geographic location
   */
  async searchByLocation(lat, lon, radius = 50) {
    const cacheKey = `location_${lat}_${lon}_${radius}`;

    return this.getCachedData(cacheKey, async () => {
      const response = await this.makeRequest(`/search/location?lat=${lat}&lon=${lon}&radius=${radius}`);
      return {
        query: response.query,
        results: response.data.location
      };
    }, 10 * 60 * 1000); // 10 minutes cache
  }

  /**
   * Get otolith gallery
   */
  async getOtolithGallery(limit = 50, offset = 0) {
    const cacheKey = `otolith_gallery_${limit}_${offset}`;

    return this.getCachedData(cacheKey, async () => {
      const response = await this.makeRequest(`/otolith/gallery?limit=${limit}&offset=${offset}`);
      return {
        otoliths: response.data,
        total: response.total,
        limit: response.limit,
        offset: response.offset
      };
    }, 5 * 60 * 1000); // 5 minutes cache
  }

  /**
   * Find related datasets
   */
  async getRelatedDatasets(datasetId) {
    const cacheKey = `related_${datasetId}`;

    return this.getCachedData(cacheKey, async () => {
      const response = await this.makeRequest(`/related/${datasetId}`);
      return {
        primaryDataset: response.primary_dataset,
        relatedDatasets: response.data
      };
    }, 15 * 60 * 1000); // 15 minutes cache
  }

  /**
   * Get health status
   */
  async getHealthStatus() {
    // Don't cache health status
    const response = await this.makeRequest('/health');
    return response;
  }

  /**
   * Export data
   */
  async exportData(exportRequest) {
    const response = await this.makeRequest('/export', {
      method: 'POST',
      body: JSON.stringify(exportRequest)
    });
    return response;
  }

  /**
   * Batch operations for multiple requests
   */
  async batchRequest(requests) {
    try {
      const promises = requests.map(request => {
        const { endpoint, options } = request;
        return this.makeRequest(endpoint, options);
      });

      const results = await Promise.allSettled(promises);

      return results.map((result, index) => ({
        request: requests[index],
        success: result.status === 'fulfilled',
        data: result.status === 'fulfilled' ? result.value : null,
        error: result.status === 'rejected' ? result.reason : null
      }));
    } catch (error) {
      console.error('Batch request failed:', error);
      throw error;
    }
  }

  /**
   * Utility methods for data processing
   */

  /**
   * Calculate distance between two coordinates
   */
  calculateDistance(lat1, lon1, lat2, lon2) {
    const R = 6371; // Earth's radius in kilometers
    const dLat = this.toRadians(lat2 - lat1);
    const dLon = this.toRadians(lon2 - lon1);
    const a =
      Math.sin(dLat/2) * Math.sin(dLat/2) +
      Math.cos(this.toRadians(lat1)) * Math.cos(this.toRadians(lat2)) *
      Math.sin(dLon/2) * Math.sin(dLon/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    return R * c;
  }

  toRadians(degrees) {
    return degrees * (Math.PI/180);
  }

  /**
   * Format dataset for display
   */
  formatDataset(dataset) {
    return {
      ...dataset,
      formattedTitle: dataset.title || 'Untitled Dataset',
      domainLabel: this.getDomainLabel(dataset.domain),
      sourceLabel: dataset.source === 'oasis' ? 'OASIS' : 'CrossDomain',
      hasCoordinates: dataset.spatial_coverage &&
                     dataset.spatial_coverage.lat_min !== undefined,
      hasTimeData: dataset.temporal_coverage &&
                   dataset.temporal_coverage.start_time,
      statusColor: this.getStatusColor(dataset.processing_status)
    };
  }

  /**
   * Get human-readable domain label
   */
  getDomainLabel(domain) {
    const labels = {
      oceanographic: 'Oceanographic',
      taxonomy: 'Taxonomy',
      edna: 'eDNA',
      biodiversity: 'Biodiversity',
      otolith: 'Otolith'
    };
    return labels[domain] || domain;
  }

  /**
   * Get status color for UI
   */
  getStatusColor(status) {
    const colors = {
      completed: 'green',
      processing: 'yellow',
      failed: 'red',
      pending: 'gray'
    };
    return colors[status] || 'gray';
  }

  /**
   * Validate coordinates
   */
  validateCoordinates(lat, lon) {
    const latitude = parseFloat(lat);
    const longitude = parseFloat(lon);

    if (isNaN(latitude) || isNaN(longitude)) {
      throw new Error('Invalid coordinates: must be numbers');
    }

    if (latitude < -90 || latitude > 90) {
      throw new Error('Invalid latitude: must be between -90 and 90');
    }

    if (longitude < -180 || longitude > 180) {
      throw new Error('Invalid longitude: must be between -180 and 180');
    }

    return { lat: latitude, lon: longitude };
  }

  /**
   * Format species name for search
   */
  formatSpeciesName(name) {
    return name.trim()
               .replace(/\s+/g, ' ')
               .toLowerCase()
               .split(' ')
               .map(word => word.charAt(0).toUpperCase() + word.slice(1))
               .join(' ');
  }

  /**
   * Debounce function for search inputs
   */
  debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }

  /**
   * Error handling utilities
   */
  handleError(error, context = '') {
    console.error(`CrossDomain Service Error ${context}:`, error);

    if (error.message.includes('Network')) {
      return {
        type: 'network',
        message: 'Network connection error. Please check your internet connection.',
        recoverable: true
      };
    }

    if (error.message.includes('401') || error.message.includes('403')) {
      return {
        type: 'auth',
        message: 'Authentication error. Please log in again.',
        recoverable: false
      };
    }

    if (error.message.includes('500')) {
      return {
        type: 'server',
        message: 'Server error. Please try again later.',
        recoverable: true
      };
    }

    return {
      type: 'unknown',
      message: error.message || 'An unexpected error occurred.',
      recoverable: true
    };
  }
}

// Create and export singleton instance
export const crossDomainService = new CrossDomainService();
export default crossDomainService;
