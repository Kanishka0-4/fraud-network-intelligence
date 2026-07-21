// Application State
const state = {
    activeTab: 'dashboard',
    stats: null,
    networks: [],
    locations: [],
    selectedNode: null,
    activeNetworkId: null,
    // Charts cache
    charts: {
        categories: null,
        risk: null
    },
    // Map cache
    map: null,
    mapMarkers: []
};

// API Base URL
const API_BASE = '';

// DOM Elements
const menuButtons = document.querySelectorAll('.menu-btn');
const tabPanes = document.querySelectorAll('.tab-pane');
const refreshBtn = document.getElementById('refresh-data-btn');

// Start Application
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    syncData();
    initIngestForms();

    refreshBtn.addEventListener('click', () => {
        syncData();
    });

    const closeDetailsBtn = document.getElementById('btn-close-node-details');
    if (closeDetailsBtn) {
        closeDetailsBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            d3.selectAll('.node-group').style('opacity', 1);
            d3.selectAll('.link').style('opacity', 0.6);
            hideNodeDetailsSidebar();
        });
    }

    const closeCompModalBtn = document.getElementById('btn-close-complaint-modal');
    if (closeCompModalBtn) {
        closeCompModalBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            document.getElementById('complaint-detail-modal').classList.add('d-none');
        });
    }

    const compModal = document.getElementById('complaint-detail-modal');
    if (compModal) {
        compModal.addEventListener('click', (e) => {
            if (e.target === compModal) {
                compModal.classList.add('d-none');
            }
        });
    }
});

// Navigation Handling
function initNavigation() {
    menuButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabName = btn.dataset.tab;
            
            // Close complaint details modal on tab change
            const compModal = document.getElementById('complaint-detail-modal');
            if (compModal) {
                compModal.classList.add('d-none');
            }

            // Update active menu state
            menuButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Update tab panes
            tabPanes.forEach(pane => pane.classList.remove('active'));
            document.getElementById(`tab-${tabName}`).classList.add('active');

            state.activeTab = tabName;
            
            // Trigger tab specific initializations
            onTabChange(tabName);
        });
    });
}

function onTabChange(tabName) {
    // Update Page Header Titles
    const titleEl = document.getElementById('page-title');
    const subtitleEl = document.getElementById('page-subtitle');

    if (tabName === 'dashboard') {
        titleEl.textContent = 'Operational Overview';
        subtitleEl.textContent = 'Interactive cybercrime network analysis and priority ranking';
        renderDashboardCharts();
    } else if (tabName === 'network') {
        titleEl.textContent = 'Network Explorer';
        subtitleEl.textContent = 'Graph linkages mapping repeat offender infrastructure';
        renderGlobalGraph();
    } else if (tabName === 'geospatial') {
        titleEl.textContent = 'Geospatial Hotspots';
        subtitleEl.textContent = 'Mapping localized complaint density and fraud activity';
        initGeospatialMap();
    } else if (tabName === 'queue') {
        titleEl.textContent = 'Investigation Queue';
        subtitleEl.textContent = 'Detected coordinated fraud rings sorted by risk priority';
        renderQueueTable();
    } else if (tabName === 'ingest') {
        titleEl.textContent = 'Complaint Ingest';
        subtitleEl.textContent = 'Ingest unstructured complaint narratives to parse entities and check linkages';
    }
}

// Data Synchronizer
async function syncData() {
    refreshBtn.disabled = true;
    refreshBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Syncing...';

    try {
        // 1. Fetch Stats
        const statsRes = await fetch(`${API_BASE}/api/dashboard/stats`);
        state.stats = await statsRes.json();
        populateStatsUI();

        // 2. Fetch Networks List
        const netRes = await fetch(`${API_BASE}/api/networks`);
        state.networks = await netRes.json();

        // 3. Fetch Locations
        const locRes = await fetch(`${API_BASE}/api/geospatial/locations`);
        state.locations = await locRes.json();

        // Render current active tab
        onTabChange(state.activeTab);

    } catch (err) {
        console.error('Error syncing data:', err);
        alert('Failed to synchronize data with the backend server.');
    } finally {
        refreshBtn.disabled = false;
        refreshBtn.innerHTML = '<i class="fa-solid fa-rotate"></i> Sync Data';
    }
}

// Populate stats numbers in dashboard KPI cards
function populateStatsUI() {
    if (!state.stats) return;

    document.getElementById('stat-total-complaints').textContent = Number(state.stats.total_complaints).toLocaleString();
    document.getElementById('stat-total-loss').textContent = '₹' + Number(state.stats.total_loss).toLocaleString(undefined, { maximumFractionDigits: 0 });
    document.getElementById('stat-active-networks').textContent = Number(state.stats.active_networks).toLocaleString();
    document.getElementById('stat-total-entities').textContent = Number(state.stats.total_entities).toLocaleString();

    // Populate Recent Ingested table in Dashboard
    const tbody = document.getElementById('recent-complaints-tbody');
    tbody.innerHTML = '';

    if (!state.stats.recent_complaints || state.stats.recent_complaints.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">No complaints ingested yet.</td></tr>';
        return;
    }

    state.stats.recent_complaints.forEach(c => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong>${c.complaint_id}</strong></td>
            <td>${c.category || 'Uncategorized'}</td>
            <td>₹${Number(c.amount).toLocaleString()}</td>
            <td>${c.location || 'Unknown'}</td>
            <td>${c.risk_score}</td>
            <td><span class="badge ${getRiskBadgeClass(c.risk_level)}">${c.risk_level}</span></td>
            <td>
                <button class="btn btn-primary btn-xs details-comp-btn" data-cid="${c.complaint_id}" style="margin-right: 6px;">
                    <i class="fa-solid fa-info-circle"></i> Details
                </button>
                <button class="btn btn-secondary btn-xs examine-comp-btn" data-cid="${c.complaint_id}">
                    <i class="fa-solid fa-eye"></i> Examine
                </button>
                <button class="btn btn-danger btn-xs delete-comp-btn" data-cid="${c.complaint_id}" style="margin-left: 6px;">
                    <i class="fa-solid fa-trash"></i> Delete
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });

    // Attach event listeners to recent list "Details" buttons
    tbody.querySelectorAll('.details-comp-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const cid = btn.dataset.cid;
            openComplaintModal(cid);
        });
    });

    // Attach event listeners to recent list "Examine" buttons
    tbody.querySelectorAll('.examine-comp-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const cid = btn.dataset.cid;
            examineComplaintDirect(cid);
        });
    });

    // Attach event listeners to recent list "Delete" buttons
    tbody.querySelectorAll('.delete-comp-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            e.stopPropagation();
            const cid = btn.dataset.cid;
            if (confirm(`Are you sure you want to delete complaint ${cid}?`)) {
                try {
                    const res = await fetch(`${API_BASE}/api/complaints/${cid}`, {
                        method: 'DELETE'
                    });
                    if (res.ok) {
                        syncData();
                    } else {
                        alert('Failed to delete complaint.');
                    }
                } catch (err) {
                    console.error(err);
                    alert('Error deleting complaint: ' + err.message);
                }
            }
        });
    });

    // Dashboard complaints search binding
    const dashSearch = document.getElementById('dashboard-complaint-search');
    if (dashSearch && !state.dashSearchBound) {
        dashSearch.oninput = () => {
            const q = dashSearch.value.toLowerCase().trim();
            const rows = tbody.querySelectorAll('tr');
            rows.forEach(row => {
                if (row.cells.length < 2) return; // Skip empty row
                const cid = row.cells[0].textContent.toLowerCase();
                const cat = row.cells[1].textContent.toLowerCase();
                const loc = row.cells[3].textContent.toLowerCase();
                if (cid.includes(q) || cat.includes(q) || loc.includes(q)) {
                    row.classList.remove('d-none');
                } else {
                    row.classList.add('d-none');
                }
            });
        };
        state.dashSearchBound = true;
    }

    if (dashSearch && dashSearch.value.trim()) {
        dashSearch.dispatchEvent(new Event('input'));
    }
}

function getRiskBadgeClass(level) {
    switch (level ? level.toUpperCase() : '') {
        case 'CRITICAL': return 'badge-critical';
        case 'HIGH': return 'badge-high';
        case 'MEDIUM': return 'badge-medium';
        default: return 'badge-low';
    }
}

// Render Dashboard Analytics Charts
function renderDashboardCharts() {
    if (!state.stats) return;

    // 1. Scam Category Distribution Chart (Horizontal Bar Chart)
    const catCanvas = document.getElementById('scamCategoryChart');
    if (state.charts.categories) {
        state.charts.categories.destroy();
    }

    const categories = Object.keys(state.stats.category_distribution);
    const counts = Object.values(state.stats.category_distribution);

    state.charts.categories = new Chart(catCanvas, {
        type: 'bar',
        data: {
            labels: categories,
            datasets: [{
                label: 'Complaints',
                data: counts,
                backgroundColor: 'rgba(59, 130, 246, 0.6)',
                borderColor: '#3b82f6',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9ca3af' }
                },
                y: {
                    grid: { display: false },
                    ticks: { color: '#9ca3af', font: { size: 11 } }
                }
            }
        }
    });

    // 2. Risk Level Distribution (Doughnut Chart)
    const riskCanvas = document.getElementById('riskDistributionChart');
    if (state.charts.risk) {
        state.charts.risk.destroy();
    }

    const riskLevels = Object.keys(state.stats.risk_distribution);
    const riskCounts = Object.values(state.stats.risk_distribution);
    const riskColors = ['#ef4444', '#f97316', '#eab308', '#10b981']; // CRITICAL, HIGH, MEDIUM, LOW

    state.charts.risk = new Chart(riskCanvas, {
        type: 'doughnut',
        data: {
            labels: riskLevels,
            datasets: [{
                data: riskCounts,
                backgroundColor: riskColors.map(c => c + '33'),
                borderColor: riskColors,
                borderWidth: 2,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#9ca3af', padding: 16 }
                }
            },
            cutout: '70%'
        }
    });
}

// --- D3 Network Graph Visualization ---

let globalSimulation = null;

async function renderGlobalGraph() {
    const container = document.getElementById('d3-graph-container');
    container.innerHTML = ''; // Clear loading

    try {
        // Fetch top 15 high-risk networks graph representation
        const res = await fetch(`${API_BASE}/api/graph/overview?limit=15`);
        const graphData = await res.json();

        if (!graphData.nodes || graphData.nodes.length === 0) {
            container.innerHTML = '<div class="graph-loading">No graph components to display. Seed database first.</div>';
            return;
        }

        drawD3Graph(container, graphData);
        initGraphSearch(graphData.nodes);

    } catch (err) {
        console.error('Error drawing D3 graph:', err);
        container.innerHTML = '<div class="graph-loading text-red">Failed to render graph canvas.</div>';
    }
}

function drawD3Graph(container, data) {
    const width = container.clientWidth;
    const height = container.clientHeight;

    const svg = d3.select(container)
        .append('svg')
        .attr('width', '100%')
        .attr('height', '100%')
        .attr('viewBox', [0, 0, width, height]);

    // Zoom container
    const g = svg.append('g');

    // Zoom behaviors
    const zoom = d3.zoom()
        .scaleExtent([0.1, 8])
        .on('zoom', (event) => {
            g.attr('transform', event.transform);
        });

    svg.call(zoom);

    // Zoom controls mapping
    document.getElementById('btn-zoom-in').onclick = () => svg.transition().call(zoom.scaleBy, 1.3);
    document.getElementById('btn-zoom-out').onclick = () => svg.transition().call(zoom.scaleBy, 1 / 1.3);
    document.getElementById('btn-zoom-reset').onclick = () => svg.transition().call(zoom.transform, d3.zoomIdentity);

    // Force Simulation setup
    const simulation = d3.forceSimulation(data.nodes)
        .force('link', d3.forceLink(data.links).id(d => d.id).distance(60))
        .force('charge', d3.forceManyBody().strength(-180))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(d => d.node_type === 'complaint' ? 24 : 18));

    globalSimulation = simulation;

    // Draw Links
    const link = g.append('g')
        .selectAll('line')
        .data(data.links)
        .join('line')
        .attr('class', 'link');

    // Draw Nodes
    const node = g.append('g')
        .selectAll('g')
        .data(data.nodes)
        .join('g')
        .attr('class', 'node-group')
        .call(drag(simulation));

    // Render node shapes/colors
    node.append('circle')
        .attr('class', 'node')
        .attr('r', d => d.node_type === 'complaint' ? 10 : 7)
        .attr('fill', d => {
            if (d.node_type === 'complaint') {
                switch (d.risk_level) {
                    case 'CRITICAL': return '#ef4444';
                    case 'HIGH': return '#f97316';
                    case 'MEDIUM': return '#eab308';
                    default: return '#10b981';
                }
            } else {
                // Entity color
                switch (d.entity_type) {
                    case 'phone': return '#a855f7';
                    case 'upi': return '#ec4899';
                    case 'bank_account': return '#3b82f6';
                    case 'url': return '#14b8a6';
                    case 'voice_print': return '#fb7185';
                    default: return '#9ca3af';
                }
            }
        })
        .attr('stroke', 'rgba(255, 255, 255, 0.2)')
        .attr('stroke-width', 1.5);

    // Draw text labels
    node.append('text')
        .attr('class', 'node-label')
        .attr('dy', d => d.node_type === 'complaint' ? 18 : 15)
        .attr('text-anchor', 'middle')
        .text(d => {
            if (d.node_type === 'complaint') return d.id;
            // Truncate long URLs or UPI IDs
            const val = d.label;
            return val.length > 18 ? val.substring(0, 16) + '...' : val;
        });

    // Add double-click click listeners for Inspection details
    node.on('click', (event, d) => {
        showNodeDetailsSidebar(d);
        // Highlight linked nodes
        node.style('opacity', n => n.id === d.id || isConnected(d, n, data.links) ? 1 : 0.25);
        link.style('opacity', l => l.source.id === d.id || l.target.id === d.id ? 1 : 0.1);
    });

    // Clicking SVG background clears selections
    svg.on('click', (event) => {
        if (event.target.tagName === 'svg') {
            node.style('opacity', 1);
            link.style('opacity', 0.6);
            hideNodeDetailsSidebar();
        }
    });

    // Physics tick
    simulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

    // Drag behavior helper
    function drag(simulation) {
        function dragstarted(event) {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            event.subject.fx = event.subject.x;
            event.subject.fy = event.subject.y;
        }
        
        function dragged(event) {
            event.subject.fx = event.x;
            event.subject.fy = event.y;
        }
        
        function dragended(event) {
            if (!event.active) simulation.alphaTarget(0);
            event.subject.fx = null;
            event.subject.fy = null;
        }
        
        return d3.drag()
            .on('start', dragstarted)
            .on('drag', dragged)
            .on('end', dragended);
    }
}

function isConnected(a, b, links) {
    return links.some(l => 
        (l.source.id === a.id && l.target.id === b.id) || 
        (l.source.id === b.id && l.target.id === a.id)
    );
}

// D3 Node Search In Graph
function initGraphSearch(nodes) {
    const searchInput = document.getElementById('network-graph-search');
    
    searchInput.oninput = () => {
        const q = searchInput.value.toLowerCase().trim();
        if (!q) {
            d3.selectAll('.node-group').style('opacity', 1);
            return;
        }
        
        d3.selectAll('.node-group').style('opacity', n => {
            const matchesId = n.id.toLowerCase().includes(q);
            const matchesLabel = n.label.toLowerCase().includes(q);
            return (matchesId || matchesLabel) ? 1 : 0.15;
        });
    };
}

// Side Panel updates for selected graph nodes
function showNodeDetailsSidebar(node) {
    document.getElementById('graph-details-default').classList.add('d-none');
    
    const activePanel = document.getElementById('graph-details-active');
    activePanel.classList.remove('d-none');
    
    const badge = document.getElementById('details-node-badge');
    const title = document.getElementById('details-node-title');
    const compSection = document.getElementById('details-complaint-section');
    const entSection = document.getElementById('details-entity-section');

    title.textContent = node.label;
    
    if (node.node_type === 'complaint') {
        badge.textContent = 'COMPLAINT';
        badge.className = 'node-badge';
        compSection.classList.remove('d-none');
        entSection.classList.add('d-none');

        // Set loading states
        document.getElementById('details-comp-category').textContent = 'Loading...';
        document.getElementById('details-comp-amount').textContent = '...';
        document.getElementById('details-comp-location').textContent = '...';
        document.getElementById('details-comp-risk-score').textContent = '...';
        document.getElementById('details-comp-narrative').textContent = 'Loading...';
        
        const aiSumBox = document.getElementById('details-comp-ai-summary');
        if (aiSumBox) {
            aiSumBox.innerHTML = '<div class="summary-loading"><i class="fa-solid fa-circle-notch fa-spin"></i> Generating case brief...</div>';
        }

        // Fetch detailed complaint data
        fetch(`${API_BASE}/api/complaints/${node.id}`)
            .then(res => res.ok ? res.json() : Promise.reject())
            .then(comp => {
                document.getElementById('details-comp-category').textContent = comp.category || 'Unclassified';
                document.getElementById('details-comp-amount').textContent = '₹' + Number(comp.amount).toLocaleString();
                document.getElementById('details-comp-location').textContent = comp.location || 'Unknown';
                document.getElementById('details-comp-risk-score').textContent = comp.risk_score;
                
                const rlevel = document.getElementById('details-comp-risk-level');
                rlevel.textContent = comp.risk_level;
                rlevel.className = `detail-badge ${getRiskBadgeClass(comp.risk_level)}`;
                
                document.getElementById('details-comp-narrative').textContent = comp.crimeaditionalinfo;
                
                // Render markdown for AI summary
                if (aiSumBox) {
                    renderMarkdown(aiSumBox, comp.ai_summary);
                }
            })
            .catch(() => {
                document.getElementById('details-comp-narrative').textContent = 'Failed to load details.';
                if (aiSumBox) aiSumBox.textContent = 'Failed to generate AI brief.';
            });
            
    } else {
        // Entity node
        badge.textContent = node.entity_type.toUpperCase().replace('_', ' ');
        badge.className = `node-badge badge-${node.entity_type}`;
        compSection.classList.add('d-none');
        entSection.classList.remove('d-none');

        document.getElementById('details-ent-type').textContent = node.entity_type.toUpperCase().replace('_', ' ');
        document.getElementById('details-ent-value').textContent = node.label;
        
        // Find degree and links dynamically from the SVG graph
        const linksCount = d3.selectAll('.link').filter(l => l.source.id === node.id || l.target.id === node.id).size();
        document.getElementById('details-ent-degree').textContent = linksCount;

        const linksList = document.getElementById('details-ent-links');
        linksList.innerHTML = '';

        // Find linked complaint nodes in SVG
        const linkedComplaints = [];
        d3.selectAll('.link')
            .filter(l => l.source.id === node.id || l.target.id === node.id)
            .each(l => {
                const targetCompId = l.source.id === node.id ? l.target.id : l.source.id;
                // Verify it's a complaint node
                const targetNode = d3.selectAll('.node-group').filter(n => n.id === targetCompId).datum();
                if (targetNode && targetNode.node_type === 'complaint') {
                    linkedComplaints.push(targetNode);
                }
            });

        linkedComplaints.forEach(c => {
            const li = document.createElement('li');
            li.innerHTML = `<strong>${c.id}</strong> - ${c.category || 'Unclassified'}`;
            li.onclick = () => {
                showNodeDetailsSidebar(c);
            };
            linksList.appendChild(li);
        });
    }
}

function loadSingleComplaintSidebarFallback(cid) {
    // Queries stats or recent complaints list
    if (state.stats && state.stats.recent_complaints) {
        const comp = state.stats.recent_complaints.find(c => c.complaint_id === cid);
        if (comp) {
            document.getElementById('details-comp-category').textContent = comp.category;
            document.getElementById('details-comp-amount').textContent = '₹' + Number(comp.amount).toLocaleString();
            document.getElementById('details-comp-location').textContent = comp.location || 'Unknown';
            document.getElementById('details-comp-risk-score').textContent = comp.risk_score;
            
            const rlevel = document.getElementById('details-comp-risk-level');
            rlevel.textContent = comp.risk_level;
            rlevel.className = `detail-badge ${getRiskBadgeClass(comp.risk_level)}`;
            
            // For narrative, we might need a separate call or it might be loaded in fallback
            document.getElementById('details-comp-narrative').textContent = 'Examine queue details for full text.';
        }
    }
}

function hideNodeDetailsSidebar() {
    document.getElementById('graph-details-default').classList.remove('d-none');
    document.getElementById('graph-details-active').classList.add('d-none');
}

// Redirect and open a specific complaint in detail
function examineComplaintDirect(cid) {
    // Find network ID of this complaint
    let networkId = "";
    if (state.stats && state.stats.recent_complaints) {
        const c = state.stats.recent_complaints.find(comp => comp.complaint_id === cid);
        if (c) networkId = c.network_id;
    }

    if (networkId) {
        // Switch to Queue and open Network drawer
        document.querySelector('.menu-btn[data-tab="queue"]').click();
        openNetworkDrawer(networkId);
    } else {
        // Switch to Network Explorer and trigger click on that node
        document.querySelector('.menu-btn[data-tab="network"]').click();
        setTimeout(() => {
            const nodeGrp = d3.selectAll('.node-group').filter(n => n.id === cid);
            if (!nodeGrp.empty()) {
                const datum = nodeGrp.datum();
                showNodeDetailsSidebar(datum);
            }
        }, 500);
    }
}


// --- Geospatial Leaflet Map ---

function initGeospatialMap() {
    if (state.map) {
        // Redraw container fix for resizing
        setTimeout(() => state.map.invalidateSize(), 200);
        return;
    }

    // Centered on India
    state.map = L.map('map').setView([21.7679, 78.8718], 5);

    // Dark Map tiles to match UI
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; CartoDB',
        subdomains: 'abcd',
        maxZoom: 20
    }).addTo(state.map);

    renderGeospatialMarkers();
}

function renderGeospatialMarkers() {
    if (!state.map || !state.locations) return;

    // Clear old markers
    state.mapMarkers.forEach(m => state.map.removeLayer(m));
    state.mapMarkers = [];

    // Group locations to calculate sizes or show lists
    const cityCounts = {};

    state.locations.forEach(loc => {
        const lat = parseFloat(loc.latitude);
        const lon = parseFloat(loc.longitude);
        
        if (isNaN(lat) || isNaN(lon)) return;

        cityCounts[loc.location] = (cityCounts[loc.location] || 0) + 1;

        // Choose marker color by risk
        let color = '#3b82f6'; // Low
        if (loc.risk_level === 'CRITICAL') color = '#ef4444';
        else if (loc.risk_level === 'HIGH') color = '#f97316';
        else if (loc.risk_level === 'MEDIUM') color = '#eab308';

        // Draw Circle Marker
        const marker = L.circleMarker([lat, lon], {
            radius: 8,
            fillColor: color,
            color: '#fff',
            weight: 1.5,
            opacity: 1,
            fillOpacity: 0.8
        }).addTo(state.map);

        const popupContent = `
            <div class="map-popup">
                <strong>Complaint: ${loc.complaint_id}</strong><br/>
                Category: ${loc.category || 'Unclassified'}<br/>
                Loss: ₹${Number(loc.amount).toLocaleString()}<br/>
                Location: ${loc.location}<br/>
                Risk Score: <strong>${loc.risk_score}</strong> (${loc.risk_level})
            </div>
        `;
        marker.bindPopup(popupContent);
        state.mapMarkers.push(marker);
    });

    // Populate Sidebar City list
    const cityListEl = document.getElementById('map-cities-list');
    cityListEl.innerHTML = '';

    const sortedCities = Object.entries(cityCounts).sort((a,b) => b[1] - a[1]);
    
    if (sortedCities.length === 0) {
        cityListEl.innerHTML = '<div class="text-muted">No location data extracted.</div>';
        return;
    }

    sortedCities.slice(0, 10).forEach(([city, count]) => {
        const div = document.createElement('div');
        div.className = 'map-list-item';
        div.innerHTML = `
            <span class="map-city-name">${city}</span>
            <span class="map-city-count">${count} cases</span>
        `;
        cityListEl.appendChild(div);
    });
}


// --- Investigation Queue View ---

function renderQueueTable() {
    const tbody = document.getElementById('queue-networks-tbody');
    tbody.innerHTML = '';

    const q = document.getElementById('queue-search').value.toLowerCase().trim();
    const riskFilter = document.getElementById('queue-risk-filter').value;
    const sortBy = document.getElementById('queue-sort').value;

    // Filter networks
    let filtered = [...state.networks];

    if (q) {
        filtered = filtered.filter(n => 
            n.network_id.toLowerCase().includes(q) || 
            (n.top_entity && n.top_entity.toLowerCase().includes(q))
        );
    }

    if (riskFilter !== 'ALL') {
        if (riskFilter === 'CRITICAL') {
            filtered = filtered.filter(n => n.risk_level === 'CRITICAL');
        } else if (riskFilter === 'HIGH') {
            filtered = filtered.filter(n => ['CRITICAL', 'HIGH'].includes(n.risk_level));
        } else if (riskFilter === 'MEDIUM') {
            filtered = filtered.filter(n => ['CRITICAL', 'HIGH', 'MEDIUM'].includes(n.risk_level));
        }
    }

    // Sort networks
    if (sortBy === 'risk_desc') {
        filtered.sort((a, b) => b.risk_score - a.risk_score);
    } else if (sortBy === 'complaints_desc') {
        filtered.sort((a, b) => b.complaint_count - a.complaint_count);
    } else if (sortBy === 'loss_desc') {
        filtered.sort((a, b) => b.total_loss - a.total_loss);
    }

    document.getElementById('queue-networks-count').textContent = `${filtered.length} networks detected`;

    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center">No fraud networks found matching query.</td></tr>';
        return;
    }

    filtered.forEach(n => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong>${n.network_id}</strong></td>
            <td>${n.risk_score}</td>
            <td><span class="badge ${getRiskBadgeClass(n.risk_level)}">${n.risk_level}</span></td>
            <td>${n.complaint_count}</td>
            <td>₹${Number(n.total_loss).toLocaleString()}</td>
            <td><code class="code-val">${n.top_entity}</code></td>
            <td>${n.top_entity_type.toUpperCase()}</td>
            <td>
                <button class="btn btn-primary btn-xs analyze-net-btn" data-nid="${n.network_id}">
                    <i class="fa-solid fa-folder-open"></i> Analyze
                </button>
            </td>
        `;

        tr.onclick = () => openNetworkDrawer(n.network_id);
        tbody.appendChild(tr);
    });

    // Bind event listeners for search and filters if first time
    if (!state.queueEventsBound) {
        document.getElementById('queue-search').oninput = renderQueueTable;
        document.getElementById('queue-risk-filter').onchange = renderQueueTable;
        document.getElementById('queue-sort').onchange = renderQueueTable;
        state.queueEventsBound = true;
    }
}

// Drawer Component handlers
const drawer = document.getElementById('network-detail-drawer');
const closeDrawerBtn = document.getElementById('btn-close-drawer');
closeDrawerBtn.onclick = () => drawer.classList.add('d-none');

async function openNetworkDrawer(networkId) {
    state.activeNetworkId = networkId;
    drawer.classList.remove('d-none');

    document.getElementById('drawer-network-title').textContent = `Network Details (${networkId})`;
    const rlevel = document.getElementById('drawer-network-risk-level');
    
    // Clear old details
    document.getElementById('drawer-stat-complaints').textContent = '-';
    document.getElementById('drawer-stat-loss').textContent = '-';
    document.getElementById('drawer-stat-entities').textContent = '-';
    document.getElementById('drawer-stat-score').textContent = '-';
    
    const summaryBox = document.getElementById('drawer-ai-summary');
    summaryBox.innerHTML = '<div class="summary-loading"><i class="fa-solid fa-circle-notch fa-spin"></i> Fetching details...</div>';
    
    const complaintsList = document.getElementById('drawer-complaints-list');
    complaintsList.innerHTML = '';
    
    const graphContainer = document.getElementById('drawer-graph-container');
    graphContainer.innerHTML = '<div class="graph-loading"><i class="fa-solid fa-circle-notch fa-spin"></i> Rendering sub-graph...</div>';

    try {
        const res = await fetch(`${API_BASE}/api/networks/${networkId}`);
        const data = await res.json();

        // Populate header & metrics
        rlevel.textContent = data.network.risk_level;
        rlevel.className = `badge ${getRiskBadgeClass(data.network.risk_level)}`;
        
        document.getElementById('drawer-stat-complaints').textContent = data.network.complaint_count;
        document.getElementById('drawer-stat-loss').textContent = '₹' + Number(data.network.total_loss).toLocaleString();
        document.getElementById('drawer-stat-entities').textContent = data.network.entity_count;
        document.getElementById('drawer-stat-score').textContent = data.network.risk_score + ' / 100';

        // Render AI case summary markdown
        renderMarkdown(summaryBox, data.network.ai_summary || "Generating AI summary...");

        // Populate linked complaints narratives
        data.complaints.forEach(c => {
            const item = document.createElement('div');
            item.className = 'complaint-item';
            item.innerHTML = `
                <div class="complaint-item-header">
                    <span class="complaint-item-id">${c.complaint_id}</span>
                    <span class="complaint-item-meta">₹${Number(c.amount).toLocaleString()} | ${c.location || 'Unknown'}</span>
                </div>
                <p class="complaint-item-text text-muted">${c.crimeaditionalinfo}</p>
            `;
            complaintsList.appendChild(item);
        });

        // Load sub-graph details
        const graphRes = await fetch(`${API_BASE}/api/graph/network/${networkId}`);
        const subGraph = await graphRes.json();
        
        graphContainer.innerHTML = '';
        drawDrawerSubGraph(graphContainer, subGraph);

        // Bind regenerate button
        document.getElementById('btn-regenerate-summary').onclick = async (e) => {
            e.stopPropagation();
            summaryBox.innerHTML = '<div class="summary-loading"><i class="fa-solid fa-circle-notch fa-spin"></i> Regenerating Case Summary...</div>';
            try {
                const regenRes = await fetch(`${API_BASE}/api/networks/${networkId}`);
                // Simply reload drawer
                openNetworkDrawer(networkId);
            } catch (err) {
                console.error(err);
                summaryBox.innerHTML = '<div class="text-red">Regeneration failed.</div>';
            }
        };

    } catch (err) {
        console.error(err);
        summaryBox.innerHTML = '<div class="text-red">Failed to load network detail profile.</div>';
    }
}

// Render sub-graph for drawer
function drawDrawerSubGraph(container, data) {
    const width = container.clientWidth || 350;
    const height = container.clientHeight || 240;

    const svg = d3.select(container)
        .append('svg')
        .attr('width', '100%')
        .attr('height', '100%')
        .attr('viewBox', [0, 0, width, height]);

    const g = svg.append('g');

    const zoom = d3.zoom()
        .scaleExtent([0.2, 5])
        .on('zoom', (event) => g.attr('transform', event.transform));
    svg.call(zoom);

    const simulation = d3.forceSimulation(data.nodes)
        .force('link', d3.forceLink(data.links).id(d => d.id).distance(45))
        .force('charge', d3.forceManyBody().strength(-100))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(20));

    const link = g.append('g')
        .selectAll('line')
        .data(data.links)
        .join('line')
        .attr('class', 'link');

    const node = g.append('g')
        .selectAll('circle')
        .data(data.nodes)
        .join('circle')
        .attr('class', 'node')
        .attr('r', d => d.node_type === 'complaint' ? 8 : 6)
        .attr('fill', d => {
            if (d.node_type === 'complaint') {
                return '#ef4444'; // Red for complaints
            }
            switch (d.entity_type) {
                case 'phone': return '#a855f7';
                case 'upi': return '#ec4899';
                case 'bank_account': return '#3b82f6';
                case 'url': return '#14b8a6';
                case 'voice_print': return '#fb7185';
                default: return '#9ca3af';
            }
        });

    node.append('title').text(d => `${d.id}: ${d.label}`);

    simulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        node
            .attr('cx', d => d.x)
            .attr('cy', d => d.y);
    });

    // Sub-graph search binding
    const searchInput = document.getElementById('drawer-graph-search');
    if (searchInput) {
        searchInput.value = ''; // Clear search on load
        searchInput.oninput = () => {
            const q = searchInput.value.toLowerCase().trim();
            if (!q) {
                node.style('opacity', 1);
                link.style('opacity', 0.6);
                return;
            }
            node.style('opacity', n => {
                const matchesId = n.id.toLowerCase().includes(q);
                const matchesLabel = (n.label || '').toLowerCase().includes(q);
                return (matchesId || matchesLabel) ? 1 : 0.15;
            });
            link.style('opacity', 0.1);
        };
    }
}

// Basic markdown-like renderer for AI summary
function renderMarkdown(container, markdownText) {
    if (!markdownText) {
        container.textContent = '';
        return;
    }
    
    // Replace headings, bold text, lists
    let html = markdownText
        .replace(/### (.*)/g, '<h3>$1</h3>')
        .replace(/## (.*)/g, '<h3>$1</h3>')
        .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
        .replace(/- (.*)/g, '<li>$1</li>');

    // Group lists into <ul> block
    html = html.replace(/(<li>.*<\/li>)/gs, '<ul>$1</ul>');
    // Replace carriage returns with paragraphs
    html = html.split('\n\n').map(p => {
        if (p.trim().startsWith('<h3') || p.trim().startsWith('<ul')) return p;
        return `<p>${p}</p>`;
    }).join('');

    container.innerHTML = html;
}


// --- Ingestion Form Submission & CSV upload ---

function initIngestForms() {
    const ingestForm = document.getElementById('ingest-form');
    const submitBtn = document.getElementById('ingest-submit-btn');
    const successAlert = document.getElementById('ingest-success-alert');
    const successId = document.getElementById('ingest-success-id');

    ingestForm.onsubmit = async (e) => {
        e.preventDefault();
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Processing...';
        successAlert.classList.add('d-none');

        const text = document.getElementById('complaint-text-input').value;

        try {
            const res = await fetch(`${API_BASE}/api/complaints/ingest`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text })
            });

            if (!res.ok) throw new Error(await res.text());

            const data = await res.json();
            
            document.getElementById('complaint-text-input').value = '';
            successId.textContent = data.complaint_id;
            successAlert.classList.remove('d-none');
            
            // Sync database stats and reload dashboard
            syncData();

        } catch (err) {
            console.error(err);
            alert('Ingestion failed: ' + err.message);
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fa-solid fa-square-plus"></i> Run Ingest Pipeline';
        }
    };

    // Bulk Upload Form
    const uploadForm = document.getElementById('bulk-upload-form');
    const uploadBtn = document.getElementById('upload-submit-btn');
    const fileInput = document.getElementById('csv-file-input');
    const uploadAlert = document.getElementById('upload-success-alert');
    const uploadCount = document.getElementById('upload-success-count');

    // UI change file text helper
    fileInput.onchange = () => {
        const labelText = document.querySelector('.file-text');
        if (fileInput.files.length > 0) {
            labelText.textContent = `Selected: ${fileInput.files[0].name}`;
        }
    };

    uploadForm.onsubmit = async (e) => {
        e.preventDefault();
        if (fileInput.files.length === 0) return;

        uploadBtn.disabled = true;
        uploadBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Processing CSV batch...';
        uploadAlert.classList.add('d-none');

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        try {
            const res = await fetch(`${API_BASE}/api/complaints/upload`, {
                method: 'POST',
                body: formData
            });

            if (!res.ok) throw new Error(await res.text());

            const data = await res.json();
            
            uploadCount.textContent = data.processed_count;
            uploadAlert.classList.remove('d-none');
            fileInput.value = '';
            document.querySelector('.file-text').textContent = 'Click to choose CSV file';

            // Sync database stats and reload dashboard
            syncData();

        } catch (err) {
            console.error(err);
            alert('Bulk upload failed: ' + err.message);
        } finally {
            uploadBtn.disabled = false;
            uploadBtn.innerHTML = '<i class="fa-solid fa-upload"></i> Upload & Process';
        }
    };

    // Audio Upload Form
    const audioForm = document.getElementById('audio-upload-form');
    if (audioForm) {
        const audioBtn = document.getElementById('audio-submit-btn');
        const audioInput = document.getElementById('audio-file-input');
        const audioAlert = document.getElementById('audio-success-alert');
        const audioSuccessId = document.getElementById('audio-success-id');
        const audioSuccessVp = document.getElementById('audio-success-vp');
        const audioSuccessScore = document.getElementById('audio-success-score');
        const audioSuccessVerdict = document.getElementById('audio-success-verdict');

        audioInput.onchange = () => {
            const labelText = document.getElementById('audio-file-text');
            if (audioInput.files.length > 0) {
                labelText.textContent = `Selected: ${audioInput.files[0].name}`;
            }
        };

        audioForm.onsubmit = async (e) => {
            e.preventDefault();
            if (audioInput.files.length === 0) return;

            audioBtn.disabled = true;
            audioBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Processing Speech AI...';
            audioAlert.classList.add('d-none');

            const formData = new FormData();
            formData.append('file', audioInput.files[0]);

            try {
                const res = await fetch(`${API_BASE}/api/complaints/ingest-audio`, {
                    method: 'POST',
                    body: formData
                });

                if (!res.ok) throw new Error(await res.text());

                const data = await res.json();
                
                audioSuccessId.textContent = data.complaint_id;
                audioSuccessVp.textContent = data.voice_print_id;
                audioSuccessScore.textContent = `${data.spoof_score}%`;
                audioSuccessVerdict.textContent = data.verdict;
                
                audioAlert.classList.remove('d-none');
                audioInput.value = '';
                document.getElementById('audio-file-text').textContent = 'Click to choose Voice Recording (MP3/WAV)';

                // Sync database stats and reload dashboard
                syncData();

            } catch (err) {
                console.error(err);
                alert('Audio ingestion failed: ' + err.message);
            } finally {
                audioBtn.disabled = false;
                audioBtn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> Transcribe & Run Forensics';
            }
        };
    }
}

async function openComplaintModal(cid) {
    const compModal = document.getElementById('complaint-detail-modal');
    if (!compModal) return;

    compModal.classList.remove('d-none');

    document.getElementById('complaint-modal-title').textContent = `Complaint Details (${cid})`;
    
    // Set loading placeholders
    document.getElementById('comp-modal-category').textContent = 'Loading...';
    document.getElementById('comp-modal-loss').textContent = '...';
    document.getElementById('comp-modal-location').textContent = '...';
    document.getElementById('comp-modal-score').textContent = '...';
    document.getElementById('comp-modal-network').textContent = '...';
    document.getElementById('comp-modal-entities').innerHTML = '<div class="text-muted"><i class="fa-solid fa-circle-notch fa-spin"></i> Extracting...</div>';
    document.getElementById('comp-modal-summary').innerHTML = '<div class="summary-loading"><i class="fa-solid fa-circle-notch fa-spin"></i> Generating case brief...</div>';
    document.getElementById('comp-modal-narrative').textContent = 'Loading...';

    try {
        const res = await fetch(`${API_BASE}/api/complaints/${cid}`);
        const comp = await res.json();

        // Populate fields
        document.getElementById('comp-modal-category').textContent = comp.category || 'Unclassified';
        document.getElementById('comp-modal-loss').textContent = '₹' + Number(comp.amount).toLocaleString();
        document.getElementById('comp-modal-location').textContent = comp.location || 'Unknown';
        document.getElementById('comp-modal-score').textContent = comp.risk_score + ' / 100';

        const voiceRow = document.getElementById('comp-modal-voice-row');
        const voiceVerdict = document.getElementById('comp-modal-voice-verdict');
        if (comp.sub_category && (comp.sub_category.includes('SPOOF') || comp.sub_category.includes('CLONE') || comp.sub_category.includes('VOICE'))) {
            voiceVerdict.textContent = comp.sub_category;
            voiceRow.style.display = 'flex';
        } else {
            voiceRow.style.display = 'none';
        }
        
        const netEl = document.getElementById('comp-modal-network');
        if (comp.network_id) {
            netEl.textContent = comp.network_id;
            netEl.style.cursor = 'pointer';
            netEl.onclick = () => {
                compModal.classList.add('d-none');
                // Switch to Queue and open Network drawer
                document.querySelector('.menu-btn[data-tab="queue"]').click();
                openNetworkDrawer(comp.network_id);
            };
        } else {
            netEl.textContent = 'None (Isolated Component)';
            netEl.style.cursor = 'default';
            netEl.onclick = null;
        }

        const rlevel = document.getElementById('complaint-modal-risk-level');
        rlevel.textContent = comp.risk_level;
        rlevel.className = `badge ${getRiskBadgeClass(comp.risk_level)}`;

        document.getElementById('comp-modal-narrative').textContent = comp.crimeaditionalinfo;

        // Render entities list
        const entitiesContainer = document.getElementById('comp-modal-entities');
        entitiesContainer.innerHTML = '';
        
        const entMap = comp.entities || {};
        const entityTypes = Object.keys(entMap);
        
        if (entityTypes.length === 0) {
            entitiesContainer.innerHTML = '<span class="text-muted">No entities extracted.</span>';
        } else {
            entityTypes.forEach(etype => {
                const values = entMap[etype] || [];
                values.forEach(val => {
                    const span = document.createElement('span');
                    span.className = `badge badge-${etype}`;
                    span.style.margin = '2px';
                    span.innerHTML = `<strong>${etype.toUpperCase()}</strong>: ${val}`;
                    entitiesContainer.appendChild(span);
                });
            });
        }

        // Render AI case brief markdown
        renderMarkdown(document.getElementById('comp-modal-summary'), comp.ai_summary);

        // Bind Regenerate button
        const regenBtn = document.getElementById('btn-regenerate-modal-summary');
        if (regenBtn) {
            regenBtn.onclick = async () => {
                regenBtn.disabled = true;
                regenBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Regenerating...';
                
                const aiSumBox = document.getElementById('comp-modal-summary');
                aiSumBox.innerHTML = '<div class="summary-loading"><i class="fa-solid fa-circle-notch fa-spin"></i> Rebuilding AI Brief...</div>';
                
                try {
                    const regenRes = await fetch(`${API_BASE}/api/complaints/${cid}/regenerate-summary`, {
                        method: 'POST'
                    });
                    if (regenRes.ok) {
                        const data = await regenRes.json();
                        renderMarkdown(aiSumBox, data.ai_summary);
                    } else {
                        aiSumBox.textContent = 'Failed to regenerate summary.';
                    }
                } catch (err) {
                    console.error(err);
                    aiSumBox.textContent = 'Failed to regenerate: ' + err.message;
                } finally {
                    regenBtn.disabled = false;
                    regenBtn.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> Regenerate';
                }
            };
        }

    } catch (err) {
        console.error(err);
        document.getElementById('comp-modal-narrative').textContent = 'Failed to load complaint data.';
    }
}
