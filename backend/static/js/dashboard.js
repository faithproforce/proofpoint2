// dashboard.js - Complete corrected version
let currentFilters = {
    // Global filters (affect cards + table)
    start_date: '',
    end_date: '',
    
    // Table filters (affect only table)
    category: '',
    transaction_type: 'outflow',
    search_query: '',
    top_n: 10
};

let currentAnomalies = [];
let availableCategories = [];
let isChatbotInitialized = false;

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard initializing...');
    
    // Set up toggle buttons - set outflow as active by default
    document.querySelectorAll('.toggle-btn').forEach(btn => {
        if (btn.dataset.type === 'outflow') {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
        
        btn.addEventListener('click', function() {
            document.querySelectorAll('.toggle-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentFilters.transaction_type = this.dataset.type;
            applyTableFilters(); // Only affects table
        });
    });

    // Set up table filter inputs
    document.getElementById('searchQuery').addEventListener('input', applyTableFilters);
    document.getElementById('topN').addEventListener('change', applyTableFilters);
    document.getElementById('categoryFilter').addEventListener('change', applyTableFilters);

    // Set default dates
    setDefaultDates();

    // Load initial data and categories
    loadCategories().then(() => {
        loadInitialData().then(() => {
            // Load anomalies AFTER main data is loaded
            setTimeout(() => {
                loadAnomalies();
            }, 500);
        });
    });
});

// Format currency
function formatCurrency(amount) {
    return 'N' + parseFloat(amount).toLocaleString('en-NG', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

// Format number
function formatNumber(num) {
    return parseInt(num).toLocaleString('en-NG');
}

// Format date for backend (convert from YYYY-MM-DD to dd-mm-yy)
function formatDateForBackend(dateString) {
    if (!dateString) return '';
    
    const date = new Date(dateString);
    const day = String(date.getDate()).padStart(2, '0');
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const year = String(date.getFullYear()).slice(-2);
    
    return `${day}-${month}-${year}`;
}

// Load analysis data
async function loadAnalysisData(filters = {}) {
    try {
        console.log('Loading analysis data with filters:', filters);
        
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(filters)
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }

        console.log('Analysis data loaded successfully');
        return data;
    } catch (error) {
        console.error('Error loading analysis:', error);
        alert('Error loading analysis: ' + error.message);
        return null;
    }
}

// Load available categories
async function loadCategories() {
    try {
        // Get initial data to extract categories
        const initialData = await loadAnalysisData({
            transaction_type: 'outflow',
            top_n: 1000
        });
        
        if (initialData && initialData.table_data) {
            // Extract unique categories from table data
            const categories = [...new Set(initialData.table_data.map(item => item.Category))].sort();
            availableCategories = categories;
            
            // Populate category dropdown
            const categorySelect = document.getElementById('categoryFilter');
            categorySelect.innerHTML = '<option value="">All Categories</option>';
            
            categories.forEach(category => {
                const option = document.createElement('option');
                option.value = category;
                option.textContent = category;
                categorySelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Error loading categories:', error);
    }
}

// Update cards (affected by global filters)
function updateCards(data) {
    console.log('Updating cards with data:', data);
    
    if (data && data.cards) {
        document.getElementById('totalInflow').textContent = formatCurrency(data.cards.total_inflow);
        document.getElementById('totalOutflow').textContent = formatCurrency(data.cards.total_outflow);
    } else {
        console.error('No card data found:', data);
    }
}

// Update table (affected by all filters)
function updateTable(data) {
    console.log('Updating table with data:', data);
    
    const tableBody = document.getElementById('tableBody');
    
    if (!data || !data.table_data || data.table_data.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="8" style="text-align: center;">No data found for the selected filters</td></tr>';
        return;
    }

    tableBody.innerHTML = data.table_data.map(transaction => {
        const safeMerchant = transaction.Name.replace(/'/g, "\\'");
        const safeCategory = transaction.Category.replace(/'/g, "\\'");
        
        return `
        <tr>
            <td>${transaction.Category}</td>
            <td>${transaction.Name}</td>
            <td>
                <span class="clickable-amount" 
                      onclick="loadDetailedTransactions('${safeCategory}', '${safeMerchant}', 'current')">
                    ${formatCurrency(transaction.Amount)}
                </span>
            </td>
            <td>
                <span class="clickable-count" 
                      onclick="loadDetailedTransactions('${safeCategory}', '${safeMerchant}', 'current')">
                    ${formatNumber(transaction.No_of_trans)}
                </span>
            </td>
            <td>
                <span class="clickable-amount" 
                      onclick="loadDetailedTransactions('${safeCategory}', '${safeMerchant}', 'before')">
                    ${formatCurrency(transaction.Amount_before)}
                </span>
            </td>
            <td>
                <span class="clickable-count" 
                      onclick="loadDetailedTransactions('${safeCategory}', '${safeMerchant}', 'before')">
                    ${formatNumber(transaction.No_of_trans_before)}
                </span>
            </td>
            <td>
                <span class="clickable-amount" 
                      onclick="loadDetailedTransactions('${safeCategory}', '${safeMerchant}', 'after')">
                    ${formatCurrency(transaction.Amount_after)}
                </span>
            </td>
            <td>
                <span class="clickable-count" 
                      onclick="loadDetailedTransactions('${safeCategory}', '${safeMerchant}', 'after')">
                    ${formatNumber(transaction.No_of_trans_after)}
                </span>
            </td>
        </tr>
        `;
    }).join('');
    
    console.log('Table updated with', data.table_data.length, 'rows');
}

// Apply global filters (date range - affect cards + table)
async function applyGlobalFilters() {
    const startDateInput = document.getElementById('startDate').value;
    const endDateInput = document.getElementById('endDate').value;
    
    const globalFilters = {
        start_date: formatDateForBackend(startDateInput),
        end_date: formatDateForBackend(endDateInput)
    };

    // Update current global filters
    currentFilters.start_date = globalFilters.start_date;
    currentFilters.end_date = globalFilters.end_date;

    const data = await loadAnalysisData(currentFilters);
    if (data) {
        updateCards(data);
        updateTable(data);
        
        // Reload anomalies with new date range
        loadAnomalies();
    }
}

// Apply table filters only (affect only table)
async function applyTableFilters() {
    const tableFilters = {
        category: document.getElementById('categoryFilter').value,
        transaction_type: currentFilters.transaction_type,
        search_query: document.getElementById('searchQuery').value,
        top_n: document.getElementById('topN').value || 10
    };

    // Only update table-specific filters
    currentFilters.category = tableFilters.category;
    currentFilters.search_query = tableFilters.search_query;
    currentFilters.top_n = tableFilters.top_n;

    const data = await loadAnalysisData(currentFilters);
    if (data) {
        updateTable(data);
        // Don't update cards as they're not affected by table filters
    }
}

// Load initial data
async function loadInitialData() {
    try {
        console.log('Loading initial data...');
        // Load initial data without any date filters
        const data = await loadAnalysisData({
            transaction_type: 'outflow',
            top_n: 10
        });
        if (data) {
            updateCards(data);
            updateTable(data);
        }
    } catch (error) {
        console.error('Error loading initial data:', error);
    }
}

// Set today's date as default end date and 30 days ago as default start date
function setDefaultDates() {
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - 30);
    
    document.getElementById('endDate').valueAsDate = endDate;
    document.getElementById('startDate').valueAsDate = startDate;
}

// ========== ANOMALY DETECTION FUNCTIONS ==========

// Load anomalies data
async function loadAnomalies() {
    try {
        console.log('Loading anomalies...');
        
        const response = await fetch('/detect_anomalies', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        
        if (data.success) {
            console.log('Anomalies loaded:', data.summary);
            currentAnomalies = data.anomalies;
            updateAnomalyCard(data.summary.total_anomalies);
            updateAnomalyTable(data.anomalies);
        } else {
            console.error('Anomaly detection failed:', data.error);
        }
    } catch (error) {
        console.error('Error loading anomalies:', error);
        // Don't show alert for anomalies - it's secondary functionality
    }
}

// Update anomaly card
function updateAnomalyCard(count) {
    document.getElementById('anomalyCount').textContent = count;
    
    // Show/hide anomaly section based on count
    const anomalySection = document.getElementById('anomalySection');
    if (count > 0) {
        anomalySection.style.display = 'block';
    } else {
        anomalySection.style.display = 'none';
    }
}

// Update anomaly table
function updateAnomalyTable(anomalies) {
    const tableBody = document.getElementById('anomalyTableBody');
    
    if (!anomalies || anomalies.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="7" style="text-align: center;">No anomalies detected</td></tr>';
        return;
    }

    tableBody.innerHTML = anomalies.map((anomaly, index) => {
        return `
        <tr class="anomaly-table-row">
            <td>${anomaly.category}</td>
            <td>${anomaly.merchant}</td>
            <td>${formatCurrency(anomaly.total_amount)}</td>
            <td>${anomaly.transaction_count}</td>
            <td>${anomaly.anomaly_type}</td>
            <td>
                <span class="severity-badge severity-${anomaly.severity.toLowerCase()}">
                    ${anomaly.severity}
                </span>
            </td>
            <td>
                <button class="view-btn" onclick="showAnomalyDetails(${index})">
                    View
                </button>
            </td>
        </tr>
        `;
    }).join('');
}

// Show anomaly details modal
function showAnomalyDetails(anomalyIndex) {
    const anomaly = currentAnomalies[anomalyIndex];
    
    // Update modal title
    document.getElementById('anomalyModalTitle').textContent = 
        `Anomaly Details - ${anomaly.merchant}`;
    
    // Create grouped display
    let modalContent = `
        <div class="anomaly-summary">
            <div class="anomaly-badges">
                <span class="anomaly-type">${anomaly.anomaly_type}</span>
                <span class="severity-badge severity-${anomaly.severity.toLowerCase()}">
                    ${anomaly.severity}
                </span>
            </div>
        </div>
    `;
    
    // Add sections for each anomaly type
    Object.entries(anomaly.transactions_by_type).forEach(([anomalyType, data]) => {
        modalContent += `
        <div class="anomaly-type-section">
            <div class="anomaly-type-header">
                <h5>${anomalyType} <span class="severity-badge severity-${data.severity.toLowerCase()}">${data.severity}</span></h5>
                <p class="anomaly-explanation">${data.explanation}</p>
                <p><strong>Total: ${formatCurrency(data.total_amount)} across ${data.transaction_count} transactions</strong></p>
            </div>
            <div class="table-container">
                <table class="modal-table">
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Channel</th>
                            <th>Amount</th>
                            <th>Details</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        // Add transactions for this anomaly type
        data.transactions.forEach(tx => {
            const amount = tx.Credit > 0 ? tx.Credit : tx.Debit;
            const date = new Date(tx.Transaction_Date).toLocaleDateString();
            
            modalContent += `
            <tr>
                <td>${date}</td>
                <td>${tx.Channel}</td>
                <td>${formatCurrency(amount)}</td>
                <td>${tx.Details}</td>
            </tr>
            `;
        });
        
        modalContent += `
                    </tbody>
                </table>
            </div>
        </div>
        `;
    });
    
    document.querySelector('#anomalyModal .modal-body').innerHTML = modalContent;
    document.getElementById('anomalyModal').style.display = 'block';
}

// Close anomaly modal
function closeAnomalyModal() {
    document.getElementById('anomalyModal').style.display = 'none';
}

// ========== TRANSACTION DETAILS MODAL FUNCTIONS ==========

// Load detailed transactions
async function loadDetailedTransactions(category, merchant, periodType) {
    try {
        // Show loading state
        document.getElementById('modalTableBody').innerHTML = `
            <tr>
                <td colspan="5" class="loading-spinner">Loading transactions...</td>
            </tr>
        `;
        
        openModal();
        
        console.log(`Loading detailed transactions - Category: ${category}, Merchant: ${merchant}, Period: ${periodType}`);
        
        const response = await fetch('/get_detailed_transactions', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                category: category,
                merchant: merchant,
                period_type: periodType,
                transaction_type: currentFilters.transaction_type,
                start_date: currentFilters.start_date,
                end_date: currentFilters.end_date
            })
        });

        const contentType = response.headers.get('content-type');
        if (!contentType || !contentType.includes('application/json')) {
            const text = await response.text();
            console.error('Non-JSON response:', text.substring(0, 200));
            throw new Error('Server returned HTML instead of JSON. Check if the route exists.');
        }

        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || `HTTP error! status: ${response.status}`);
        }
        
        if (data.error) {
            throw new Error(data.error);
        }

        console.log(`Found ${data.total_transactions} transactions, Total Amount: ${data.total_amount}`);

        // Update modal title and summary
        document.getElementById('modalTitle').textContent = `Transaction Details - ${merchant}`;
        document.getElementById('modalSummary').textContent = `${category} - ${merchant}`;
        
        let periodInfo = '';
        if (periodType === 'current') {
            periodInfo = `Current Period${currentFilters.start_date ? ` (${currentFilters.start_date} to ${currentFilters.end_date})` : ''}`;
        } else if (periodType === 'before') {
            periodInfo = `Before${currentFilters.start_date ? ` ${currentFilters.start_date}` : ' Period'}`;
        } else if (periodType === 'after') {
            periodInfo = `After${currentFilters.end_date ? ` ${currentFilters.end_date}` : ' Period'}`;
        }
        
        document.getElementById('modalPeriodInfo').innerHTML = `
            <div><strong>Period:</strong> ${periodInfo}</div>
            <div><strong>Transaction Type:</strong> ${currentFilters.transaction_type}</div>
            <div><strong>Total Amount:</strong> ${formatCurrency(data.total_amount)}</div>
            <div><strong>Total Transactions:</strong> ${data.total_transactions}</div>
        `;

        // Populate table
        if (data.transactions && data.transactions.length > 0) {
            const tableBody = document.getElementById('modalTableBody');
            tableBody.innerHTML = data.transactions.map(transaction => `
                <tr>
                    <td>${transaction.Transaction_Date}</td>
                    <td>${transaction.Channel}</td>
                    <td>${transaction.Details}</td>
                    <td>${formatCurrency(transaction.Amount)}</td>
                    <td>${formatCurrency(transaction.Balance)}</td>
                </tr>
            `).join('');
        } else {
            document.getElementById('modalTableBody').innerHTML = `
                <tr>
                    <td colspan="5" style="text-align: center;">
                        No transactions found for this period<br>
                        <small>Transaction Type: ${currentFilters.transaction_type}</small>
                    </td>
                </tr>
            `;
        }
        
    } catch (error) {
        console.error('Error loading detailed transactions:', error);
        document.getElementById('modalTableBody').innerHTML = `
            <tr>
                <td colspan="5" style="text-align: center; color: #e74c3c;">
                    Error: ${error.message}<br>
                    <small>Check console for details</small>
                </td>
            </tr>
        `;
    }
}

// Modal functions
function openModal() {
    document.getElementById('transactionModal').style.display = 'block';
}

function closeModal() {
    document.getElementById('transactionModal').style.display = 'none';
    document.getElementById('modalTableBody').innerHTML = '';
}

// Close modal when clicking outside
window.onclick = function(event) {
    const modal = document.getElementById('transactionModal');
    if (event.target === modal) {
        closeModal();
    }
    
    const anomalyModal = document.getElementById('anomalyModal');
    if (event.target === anomalyModal) {
        closeAnomalyModal();
    }
}

// ========== CHATBOT FUNCTIONS ==========

function toggleChatbot() {
    const chatbotWindow = document.getElementById('chatbotWindow');
    chatbotWindow.classList.toggle('active');
    
    // Initialize chatbot on first open if not already done
    if (!isChatbotInitialized && chatbotWindow.classList.contains('active')) {
        initializeChatbot();
    }
}

async function initializeChatbot() {
    try {
        const response = await fetch('/initialize_chatbot', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });

        const data = await response.json();
        
        if (data.success) {
            console.log('Chatbot initialized with', data.transaction_count, 'transactions');
            isChatbotInitialized = true;
        } else {
            console.error('Failed to initialize chatbot:', data.error);
            addMessage('bot', 'Sorry, I encountered an issue loading your financial data. Please try refreshing the page.');
        }
    } catch (error) {
        console.error('Error initializing chatbot:', error);
        addMessage('bot', 'Sorry, I encountered an issue loading your financial data. Please try refreshing the page.');
    }
}

function handleChatInput(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message to chat
    addMessage('user', message);
    input.value = '';
    
    // Show typing indicator
    addTypingIndicator();
    
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: message
            })
        });

        const data = await response.json();
        
        // Remove typing indicator
        removeTypingIndicator();
        
        if (data.success) {
            addMessage('bot', data.response);
        } else {
            addMessage('bot', 'Sorry, I encountered an error processing your question. Please try again.');
        }
    } catch (error) {
        console.error('Error sending message:', error);
        removeTypingIndicator();
        addMessage('bot', 'Sorry, I encountered a connection error. Please check your internet and try again.');
    }
}

function addMessage(sender, content) {
    const messagesContainer = document.getElementById('chatbotMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;
    
    messageDiv.appendChild(contentDiv);
    messagesContainer.appendChild(messageDiv);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function addTypingIndicator() {
    const messagesContainer = document.getElementById('chatbotMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot-message';
    typingDiv.id = 'typingIndicator';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content typing-indicator';
    contentDiv.textContent = 'Thinking';
    
    typingDiv.appendChild(contentDiv);
    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function removeTypingIndicator() {
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

// Close chatbot when clicking outside
document.addEventListener('click', function(event) {
    const chatbotContainer = document.querySelector('.chatbot-container');
    const chatbotWindow = document.getElementById('chatbotWindow');
    
    if (!chatbotContainer.contains(event.target) && chatbotWindow.classList.contains('active')) {
        chatbotWindow.classList.remove('active');
    }
});