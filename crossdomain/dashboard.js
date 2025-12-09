// Cross-Domain Marine Data Integration Dashboard
// Single JS file for integration into your main application

class CrossDomainDashboard {
    constructor(apiBaseUrl = 'http://localhost:5000/api') {
        this.apiBaseUrl = apiBaseUrl;
        this.currentView = 'summary';
        this.selectedDataset = null;
        this.init();
    }

    async init() {
        await this.loadSummary();
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Navigation
        document.getElementById('nav-summary')?.addEventListener('click', () => this.showSummary());
        document.getElementById('nav-explorer')?.addEventListener('click', () => this.showExplorer());
        document.getElementById('nav-search')?.addEventListener('click', () => this.showSearch());
        document.getElementById('nav-otolith')?.addEventListener('click', () => this.showOtolith());

        // Search
        document.getElementById('search-species-btn')?.addEventListener('click', () => this.searchBySpecies());
        document.getElementById('search-location-btn')?.addEventListener('click', () => this.searchByLocation());
        document.getElementById('species-search-input')?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.searchBySpecies();
        });

        // Domain filter
        document.getElementById('domain-filter')?.addEventListener('change', (e) => {
            this.filterByDomain(e.target.value);
        });
    }

    async apiCall(endpoint) {
        try {
            const response = await fetch(`${this.apiBaseUrl}${endpoint}`);
            if (!response.ok) throw new Error(`API error: ${response.status}`);
            return await response.json();
        } catch (error) {
            console.error('API call failed:', error);
            this.showError(`Failed to fetch data: ${error.message}`);
            return null;
        }
    }

    async loadSummary() {
        const summary = await this.apiCall('/summary');
        if (summary) {
            this.renderSummary(summary);
        }
    }

    renderSummary(summary) {
        const summaryEl = document.getElementById('summary-stats');
        if (!summaryEl) return;

        let html = `
            <div class="stat-card">
                <div class="stat-number">${summary.total_datasets}</div>
                <div class="stat-label">Total Datasets</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">${summary.otolith_records}</div>
                <div class="stat-label">Otolith Records</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">${summary.spatial_coverage_available}</div>
                <div class="stat-label">Spatially Mapped</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">${summary.temporal_coverage_available}</div>
                <div class="stat-label">Time Series</div>
            </div>
        `;

        summaryEl.innerHTML = html;

        // Domain breakdown
        const domainEl = document.getElementById('domain-breakdown');
        if (domainEl && summary.by_domain) {
            let domainHtml = '<div class="domain-list">';
            for (const [domain, count] of Object.entries(summary.by_domain)) {
                const percentage = ((count / summary.total_datasets) * 100).toFixed(1);
                domainHtml += `
                    <div class="domain-item">
                        <div class="domain-header">
                            <span class="domain-name">${this.capitalizeDomain(domain)}</span>
                            <span class="domain-count">${count} datasets</span>
                        </div>
                        <div class="domain-bar">
                            <div class="domain-bar-fill" style="width: ${percentage}%"></div>
                        </div>
                    </div>
                `;
            }
            domainHtml += '</div>';
            domainEl.innerHTML = domainHtml;
        }
    }

    capitalizeDomain(domain) {
        return domain.charAt(0).toUpperCase() + domain.slice(1);
    }

    showSummary() {
        this.currentView = 'summary';
        this.hideAllViews();
        document.getElementById('summary-view')?.classList.remove('hidden');
        this.setActiveNav('nav-summary');
        this.loadSummary();
    }

    async showExplorer() {
        this.currentView = 'explorer';
        this.hideAllViews();
        document.getElementById('explorer-view')?.classList.remove('hidden');
        this.setActiveNav('nav-explorer');
        await this.loadDomains();
    }

    showSearch() {
        this.currentView = 'search';
        this.hideAllViews();
        document.getElementById('search-view')?.classList.remove('hidden');
        this.setActiveNav('nav-search');
    }

    async showOtolith() {
        this.currentView = 'otolith';
        this.hideAllViews();
        document.getElementById('otolith-view')?.classList.remove('hidden');
        this.setActiveNav('nav-otolith');
        await this.loadOtolithGallery();
    }

    hideAllViews() {
        ['summary-view', 'explorer-view', 'search-view', 'otolith-view'].forEach(id => {
            document.getElementById(id)?.classList.add('hidden');
        });
    }

    setActiveNav(activeId) {
        ['nav-summary', 'nav-explorer', 'nav-search', 'nav-otolith'].forEach(id => {
            document.getElementById(id)?.classList.remove('active');
        });
        document.getElementById(activeId)?.classList.add('active');
    }

    async loadDomains() {
        const domains = await this.apiCall('/domains');
        if (!domains) return;

        const filterEl = document.getElementById('domain-filter');
        if (filterEl) {
            filterEl.innerHTML = '<option value="">All Domains</option>';
            domains.forEach(domain => {
                filterEl.innerHTML += `<option value="${domain}">${this.capitalizeDomain(domain)}</option>`;
            });
        }

        // Load all datasets by default
        this.filterByDomain('');
    }

    async filterByDomain(domain) {
        const resultsEl = document.getElementById('dataset-results');
        if (!resultsEl) return;

        resultsEl.innerHTML = '<div class="loading">Loading datasets...</div>';

        if (!domain) {
            // Load all domains
            const domains = await this.apiCall('/domains');
            if (!domains) return;

            let allDatasets = [];
            for (const d of domains) {
                const datasets = await this.apiCall(`/datasets/${d}`);
                if (datasets) {
                    allDatasets = allDatasets.concat(datasets.map(ds => ({ ...ds, domain: d })));
                }
            }
            this.renderDatasets(allDatasets);
        } else {
            const datasets = await this.apiCall(`/datasets/${domain}`);
            if (datasets) {
                this.renderDatasets(datasets);
            }
        }
    }

    renderDatasets(datasets) {
        const resultsEl = document.getElementById('dataset-results');
        if (!resultsEl) return;

        if (datasets.length === 0) {
            resultsEl.innerHTML = '<div class="no-results">No datasets found</div>';
            return;
        }

        let html = '<div class="dataset-grid">';
        datasets.forEach(dataset => {
            const status = dataset.processing_status?.status || 'unknown';
            const statusClass = status === 'completed' ? 'status-success' : 
                              status === 'failed' ? 'status-error' : 'status-warning';
            
            html += `
                <div class="dataset-card" data-id="${dataset.dataset_id}">
                    <div class="dataset-header">
                        <span class="dataset-domain ${dataset.domain}">${this.capitalizeDomain(dataset.domain)}</span>
                        <span class="dataset-status ${statusClass}">${status}</span>
                    </div>
                    <h3 class="dataset-title">${dataset.title || 'Untitled Dataset'}</h3>
                    <div class="dataset-info">
                        ${this.renderCoverageInfo(dataset)}
                    </div>
                    <button class="btn-view-details" onclick="dashboard.viewDatasetDetails('${dataset.dataset_id}')">
                        View Details & Related Data
                    </button>
                </div>
            `;
        });
        html += '</div>';
        resultsEl.innerHTML = html;
    }

    renderCoverageInfo(dataset) {
        let info = [];
        
        const spatial = dataset.spatial_coverage;
        if (spatial?.lat_min && spatial?.lat_max) {
            info.push(`<div class="info-item">📍 Lat: ${spatial.lat_min.toFixed(2)}° to ${spatial.lat_max.toFixed(2)}°</div>`);
        }
        if (spatial?.lon_min && spatial?.lon_max) {
            info.push(`<div class="info-item">📍 Lon: ${spatial.lon_min.toFixed(2)}° to ${spatial.lon_max.toFixed(2)}°</div>`);
        }
        
        const temporal = dataset.temporal_coverage;
        if (temporal?.start_time) {
            const startDate = new Date(temporal.start_time).toLocaleDateString();
            info.push(`<div class="info-item">📅 ${startDate}</div>`);
        }
        
        return info.join('') || '<div class="info-item">No spatial/temporal data</div>';
    }

    async viewDatasetDetails(datasetId) {
        const details = await this.apiCall(`/dataset/${datasetId}`);
        const related = await this.apiCall(`/related/${datasetId}`);
        
        if (!details || !related) return;

        this.showModal('Dataset Details & Cross-Domain Links', this.renderDatasetModal(details, related));
    }

    renderDatasetModal(details, related) {
        let html = `
            <div class="modal-content">
                <div class="dataset-details">
                    <h2>${details.title || 'Untitled Dataset'}</h2>
                    <div class="detail-section">
                        <h3>Domain</h3>
                        <span class="badge">${this.capitalizeDomain(details.domain)}</span>
                    </div>
                    
                    ${details.description ? `
                        <div class="detail-section">
                            <h3>Description</h3>
                            <p>${details.description}</p>
                        </div>
                    ` : ''}
                    
                    <div class="detail-section">
                        <h3>Spatial Coverage</h3>
                        ${this.renderSpatialDetails(details.spatial_coverage)}
                    </div>
                    
                    <div class="detail-section">
                        <h3>Temporal Coverage</h3>
                        ${this.renderTemporalDetails(details.temporal_coverage)}
                    </div>
                </div>
                
                <div class="related-datasets">
                    <h2>🔗 Related Datasets Across Domains</h2>
                    ${this.renderRelatedDatasets(related.related_datasets)}
                </div>
            </div>
        `;
        
        return html;
    }

    renderSpatialDetails(spatial) {
        if (!spatial || !spatial.lat_min) {
            return '<p>No spatial coverage information</p>';
        }
        
        return `
            <div class="spatial-info">
                <div>Latitude: ${spatial.lat_min}° to ${spatial.lat_max}°</div>
                <div>Longitude: ${spatial.lon_min}° to ${spatial.lon_max}°</div>
                ${spatial.depth_min ? `<div>Depth: ${spatial.depth_min}m to ${spatial.depth_max}m</div>` : ''}
                ${spatial.marine_zone ? `<div>Marine Zone: ${spatial.marine_zone}</div>` : ''}
            </div>
        `;
    }

    renderTemporalDetails(temporal) {
        if (!temporal || !temporal.start_time) {
            return '<p>No temporal coverage information</p>';
        }
        
        return `
            <div class="temporal-info">
                <div>Start: ${new Date(temporal.start_time).toLocaleString()}</div>
                ${temporal.end_time ? `<div>End: ${new Date(temporal.end_time).toLocaleString()}</div>` : ''}
                ${temporal.duration_days ? `<div>Duration: ${temporal.duration_days.toFixed(1)} days</div>` : ''}
            </div>
        `;
    }

    renderRelatedDatasets(relatedByDomain) {
        let html = '';
        
        for (const [domain, datasets] of Object.entries(relatedByDomain)) {
            if (datasets.length === 0) continue;
            
            html += `
                <div class="related-domain">
                    <h3>${this.capitalizeDomain(domain)} (${datasets.length})</h3>
                    <div class="related-list">
            `;
            
            datasets.forEach(dataset => {
                html += `
                    <div class="related-item">
                        <div class="related-header">
                            <strong>${dataset.title || 'Untitled'}</strong>
                            <span class="overlap-score">Match: ${dataset.overlap_score.toFixed(0)}%</span>
                        </div>
                        <div class="related-info">
                            ${dataset.spatial_coverage?.lat_min ? 
                                `📍 ${dataset.spatial_coverage.lat_min.toFixed(2)}°, ${dataset.spatial_coverage.lon_min.toFixed(2)}°` : ''}
                        </div>
                    </div>
                `;
            });
            
            html += `
                    </div>
                </div>
            `;
        }
        
        return html || '<p>No related datasets found</p>';
    }

    async searchBySpecies() {
        const input = document.getElementById('species-search-input');
        const resultsEl = document.getElementById('species-results');
        
        if (!input || !resultsEl) return;
        
        const speciesName = input.value.trim();
        if (!speciesName) {
            this.showError('Please enter a species name');
            return;
        }
        
        resultsEl.innerHTML = '<div class="loading">Searching...</div>';
        
        const results = await this.apiCall(`/search/species?name=${encodeURIComponent(speciesName)}`);
        if (!results) return;
        
        this.renderSpeciesResults(results);
    }

    renderSpeciesResults(results) {
        const resultsEl = document.getElementById('species-results');
        if (!resultsEl) return;
        
        let html = '<div class="search-results">';
        
        // Otolith results
        if (results.otolith && results.otolith.length > 0) {
            html += `
                <div class="result-section">
                    <h3>Otolith Records (${results.otolith.length})</h3>
                    <div class="otolith-grid">
            `;
            
            results.otolith.forEach(item => {
                html += `
                    <div class="otolith-card">
                        <img src="${item.image_url}" alt="${item.scientific_name}" 
                             onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22><rect fill=%22%23ddd%22 width=%22200%22 height=%22200%22/><text x=%2250%25%22 y=%2250%25%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22>No Image</text></svg>'">
                        <div class="otolith-info">
                            <div class="species-name">${item.scientific_name}</div>
                            <div class="family-name">${item.family}</div>
                            <div class="location">${item.location || 'Unknown location'}</div>
                            ${item.detail_url ? `<a href="${item.detail_url}" target="_blank" class="btn-link">View Details</a>` : ''}
                        </div>
                    </div>
                `;
            });
            
            html += `
                    </div>
                </div>
            `;
        }
        
        // Taxonomy results
        if (results.taxonomy && results.taxonomy.length > 0) {
            html += `
                <div class="result-section">
                    <h3>Taxonomy Datasets (${results.taxonomy.length})</h3>
                    <div class="dataset-list">
            `;
            
            results.taxonomy.forEach(item => {
                html += `
                    <div class="dataset-item">
                        <strong>${item.title}</strong>
                        <span class="note">${item.note}</span>
                    </div>
                `;
            });
            
            html += `
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        
        if (results.otolith.length === 0 && results.taxonomy.length === 0) {
            html = '<div class="no-results">No results found for this species</div>';
        }
        
        resultsEl.innerHTML = html;
    }

    async searchByLocation() {
        const lat = document.getElementById('lat-input')?.value;
        const lon = document.getElementById('lon-input')?.value;
        const radius = document.getElementById('radius-input')?.value || 50;
        const resultsEl = document.getElementById('location-results');
        
        if (!lat || !lon || !resultsEl) {
            this.showError('Please enter latitude and longitude');
            return;
        }
        
        resultsEl.innerHTML = '<div class="loading">Searching...</div>';
        
        const results = await this.apiCall(`/search/location?lat=${lat}&lon=${lon}&radius=${radius}`);
        if (!results) return;
        
        this.renderLocationResults(results, lat, lon, radius);
    }

    renderLocationResults(results, lat, lon, radius) {
        const resultsEl = document.getElementById('location-results');
        if (!resultsEl) return;
        
        let html = `<div class="search-results">
            <div class="search-params">
                Searching within ${radius}km of ${parseFloat(lat).toFixed(4)}°, ${parseFloat(lon).toFixed(4)}°
            </div>
        `;
        
        let totalResults = 0;
        for (const domain in results) {
            totalResults += results[domain].length;
        }
        
        if (totalResults === 0) {
            html = '<div class="no-results">No datasets found in this area</div>';
            resultsEl.innerHTML = html;
            return;
        }
        
        for (const [domain, datasets] of Object.entries(results)) {
            if (datasets.length === 0) continue;
            
            html += `
                <div class="result-section">
                    <h3>${this.capitalizeDomain(domain)} (${datasets.length})</h3>
                    <div class="dataset-list">
            `;
            
            datasets.forEach(item => {
                if (item.otolith_id) {
                    // Otolith result
                    html += `
                        <div class="location-item">
                            <img src="${item.image_url}" alt="${item.scientific_name}" class="thumbnail"
                                 onerror="this.style.display='none'">
                            <div class="item-details">
                                <div class="species-name">${item.scientific_name}</div>
                                <div class="coords">${item.latitude}°, ${item.longitude}°</div>
                                <div class="location-name">${item.location}</div>
                            </div>
                        </div>
                    `;
                } else {
                    // Dataset result
                    html += `
                        <div class="location-item">
                            <div class="item-details">
                                <div class="dataset-title">${item.title}</div>
                                <div class="coords">
                                    ${item.spatial_coverage?.lat_min ? 
                                        `${item.spatial_coverage.lat_min.toFixed(2)}° to ${item.spatial_coverage.lat_max.toFixed(2)}°` : 'N/A'}
                                </div>
                            </div>
                        </div>
                    `;
                }
            });
            
            html += `
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        resultsEl.innerHTML = html;
    }

    async loadOtolithGallery() {
        const galleryEl = document.getElementById('otolith-gallery');
        if (!galleryEl) return;
        
        galleryEl.innerHTML = '<div class="loading">Loading otolith gallery...</div>';
        
        const response = await this.apiCall('/otolith/all?limit=50');
        if (!response) return;
        
        this.renderOtolithGallery(response.data);
    }

    renderOtolithGallery(otoliths) {
        const galleryEl = document.getElementById('otolith-gallery');
        if (!galleryEl) return;
        
        let html = '<div class="otolith-grid">';
        
        otoliths.forEach(otolith => {
            html += `
                <div class="otolith-card" onclick="dashboard.showOtolithDetails('${otolith.otolithID}')">
                    <img src="${otolith.image_url}" alt="${otolith.scientific_name}"
                         onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22><rect fill=%22%23ddd%22 width=%22200%22 height=%22200%22/><text x=%2250%25%22 y=%2250%25%22 dominant-baseline=%22middle%22 text-anchor=%22middle%22>No Image</text></svg>'">
                    <div class="otolith-info">
                        <div class="species-name">${otolith.scientific_name || 'Unknown'}</div>
                        <div class="family-name">${otolith.family || ''}</div>
                        <div class="otolith-id">${otolith.otolithID}</div>
                    </div>
                </div>
            `;
        });
        
        html += '</div>';
        galleryEl.innerHTML = html;
    }

    showOtolithDetails(otolithId) {
        // Find otolith in cached data or fetch from API
        this.showModal('Otolith Details', `
            <div class="loading">Loading details for ${otolithId}...</div>
            <p>Integration with full otolith database coming soon...</p>
        `);
    }

    showModal(title, content) {
        let modal = document.getElementById('modal-overlay');
        if (!modal) {
            modal = document.createElement('div');
            modal.id = 'modal-overlay';
            modal.className = 'modal-overlay';
            modal.innerHTML = `
                <div class="modal-container">
                    <div class="modal-header">
                        <h2 id="modal-title"></h2>
                        <button class="modal-close" onclick="dashboard.closeModal()">×</button>
                    </div>
                    <div class="modal-body" id="modal-body"></div>
                </div>
            `;
            document.body.appendChild(modal);
        }
        
        document.getElementById('modal-title').textContent = title;
        document.getElementById('modal-body').innerHTML = content;
        modal.classList.add('active');
    }

    closeModal() {
        const modal = document.getElementById('modal-overlay');
        if (modal) {
            modal.classList.remove('active');
        }
    }

    showError(message) {
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-toast';
        errorDiv.textContent = message;
        document.body.appendChild(errorDiv);
        
        setTimeout(() => {
            errorDiv.remove();
        }, 3000);
    }
}

// Initialize dashboard when DOM is ready
let dashboard;
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        dashboard = new CrossDomainDashboard();
    });
} else {
    dashboard = new CrossDomainDashboard();
}
