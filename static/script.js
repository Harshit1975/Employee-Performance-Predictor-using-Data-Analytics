// Professional HR Analytics Website JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize the application
    initializeApp();

    // Set up event listeners
    setupEventListeners();

    // Check if user is logged in
    checkAuthStatus();

    // Initialize hero chart
    initializeHeroChart();
});

function initializeApp() {
    // Add fade-in animation to sections
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in');
            }
        });
    }, observerOptions);

    // Observe all sections
    document.querySelectorAll('section').forEach(section => {
        observer.observe(section);
    });
}

function setupEventListeners() {
    // Navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = this.getAttribute('href').substring(1);
            showSection(targetId);

            // Update active nav link
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });

    // Auth modal triggers
    document.querySelectorAll('[onclick*="showAuthModal"]').forEach(btn => {
        btn.addEventListener('click', function() {
            const type = this.getAttribute('onclick').match(/'([^']+)'/)[1];
            showAuthModal(type);
        });
    });

    // Form submissions
    document.getElementById('loginForm')?.addEventListener('submit', handleLogin);
    document.getElementById('registerForm')?.addEventListener('submit', handleRegister);
    document.getElementById('contactForm')?.addEventListener('submit', handleContact);

    // Modal closes
    document.querySelectorAll('.modal-close').forEach(close => {
        close.addEventListener('click', function() {
            this.closest('.modal').style.display = 'none';
        });
    });

    // Click outside modal to close
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.style.display = 'none';
            }
        });
    });

    // Navbar scroll effect
    window.addEventListener('scroll', handleScroll);

    // Hamburger menu
    document.querySelector('.hamburger')?.addEventListener('click', toggleMenu);
}

function showSection(sectionId) {
    // Hide all sections
    document.querySelectorAll('main > section').forEach(section => {
        section.classList.remove('active');
    });

    // Show target section
    const targetSection = document.getElementById(sectionId);
    if (targetSection) {
        targetSection.classList.add('active');
        targetSection.scrollIntoView({ behavior: 'smooth' });
    }
}

function showAuthModal(type) {
    const modal = document.getElementById('authModal');
    const title = document.getElementById('authTitle');

    if (type === 'login') {
        title.textContent = 'Login to Your Account';
        document.getElementById('loginForm').style.display = 'block';
        document.getElementById('registerForm').style.display = 'none';
    } else {
        title.textContent = 'Create Your Account';
        document.getElementById('loginForm').style.display = 'none';
        document.getElementById('registerForm').style.display = 'block';
    }

    modal.style.display = 'flex';
}

function closeAuthModal() {
    document.getElementById('authModal').style.display = 'none';
}

function switchAuthForm(type) {
    showAuthModal(type);
}

function handleLogin(e) {
    e.preventDefault();

    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;

    // Simple validation
    if (!email || !password) {
        showNotification('Please fill in all fields', 'error');
        return;
    }

    // Check against stored users (in a real app, this would be server-side)
    const users = JSON.parse(localStorage.getItem('hrUsers') || '[]');
    const user = users.find(u => u.email === email && u.password === password);

    if (user) {
        // Login successful
        localStorage.setItem('currentUser', JSON.stringify(user));
        showNotification('Login successful! Welcome back!', 'success');
        closeAuthModal();
        updateAuthUI();
        showDashboard();
    } else {
        showNotification('Invalid email or password', 'error');
    }
}

function handleRegister(e) {
    e.preventDefault();

    const firstName = document.getElementById('registerFirstName').value;
    const lastName = document.getElementById('registerLastName').value;
    const email = document.getElementById('registerEmail').value;
    const company = document.getElementById('registerCompany').value;
    const password = document.getElementById('registerPassword').value;
    const confirmPassword = document.getElementById('registerConfirmPassword').value;

    // Validation
    if (!firstName || !lastName || !email || !password) {
        showNotification('Please fill in all required fields', 'error');
        return;
    }

    if (password !== confirmPassword) {
        showNotification('Passwords do not match', 'error');
        return;
    }

    if (password.length < 6) {
        showNotification('Password must be at least 6 characters', 'error');
        return;
    }

    // Check if user already exists
    const users = JSON.parse(localStorage.getItem('hrUsers') || '[]');
    if (users.find(u => u.email === email)) {
        showNotification('Email already registered', 'error');
        return;
    }

    // Create new user
    const newUser = {
        id: Date.now(),
        firstName,
        lastName,
        email,
        company: company || 'Not specified',
        password,
        createdAt: new Date().toISOString(),
        predictions: []
    };

    users.push(newUser);
    localStorage.setItem('hrUsers', JSON.stringify(users));
    localStorage.setItem('currentUser', JSON.stringify(newUser));

    showNotification('Account created successfully! Welcome!', 'success');
    closeAuthModal();
    updateAuthUI();
    showDashboard();
}

function handleContact(e) {
    e.preventDefault();

    const name = document.getElementById('contactName').value;
    const email = document.getElementById('contactEmail').value;
    const subject = document.getElementById('contactSubject').value;
    const message = document.getElementById('contactMessage').value;

    if (!name || !email || !subject || !message) {
        showNotification('Please fill in all fields', 'error');
        return;
    }

    // In a real app, this would send to a server
    showNotification('Thank you for your message! We\'ll get back to you soon.', 'success');
    e.target.reset();
}

function checkAuthStatus() {
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || 'null');
    if (currentUser) {
        updateAuthUI();
    }
}

function updateAuthUI() {
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || 'null');
    const authButtons = document.getElementById('authButtons');
    const userMenu = document.getElementById('userMenu');
    const userGreeting = document.getElementById('userGreeting');

    if (currentUser) {
        authButtons.style.display = 'none';
        userMenu.style.display = 'flex';
        userGreeting.textContent = `Hello, ${currentUser.firstName}!`;
    } else {
        authButtons.style.display = 'flex';
        userMenu.style.display = 'none';
    }
}

function showDashboard() {
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || 'null');
    if (!currentUser) {
        showAuthModal('login');
        return;
    }

    const modal = document.getElementById('dashboardModal');
    modal.style.display = 'flex';

    // Load default tab (predict)
    showDashboardTab('predict');
}

function closeDashboard() {
    document.getElementById('dashboardModal').style.display = 'none';
}

function showDashboardTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');

    // Load tab content
    const contentDiv = document.getElementById('dashboardContent');
    contentDiv.innerHTML = getTabContent(tabName);
}

function getTabContent(tabName) {
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || 'null');

    switch(tabName) {
        case 'predict':
            return `
                <div class="dashboard-section">
                    <h3>Employee Performance Prediction</h3>
                    <p>Enter employee details to predict their performance band.</p>

                    <form id="predictionForm" class="prediction-form">
                        <div class="form-grid">
                            <div class="form-group">
                                <label for="predAge">Age</label>
                                <input type="number" id="predAge" name="age" min="18" max="65" required>
                            </div>
                            <div class="form-group">
                                <label for="predExperience">Years of Experience</label>
                                <input type="number" id="predExperience" name="experience" min="0" max="40" required>
                            </div>
                            <div class="form-group">
                                <label for="predDepartment">Department</label>
                                <select id="predDepartment" name="department" required>
                                    <option value="">Select Department</option>
                                    <option value="Engineering">Engineering</option>
                                    <option value="Sales">Sales</option>
                                    <option value="Marketing">Marketing</option>
                                    <option value="HR">HR</option>
                                    <option value="Finance">Finance</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label for="predSalary">Monthly Salary ($)</label>
                                <input type="number" id="predSalary" name="salary" min="2000" max="20000" required>
                            </div>
                            <div class="form-group">
                                <label for="predTraining">Training Hours (Last Year)</label>
                                <input type="number" id="predTraining" name="training_hours" min="0" max="200" required>
                            </div>
                            <div class="form-group">
                                <label for="predAttendance">Attendance Rate (%)</label>
                                <input type="number" id="predAttendance" name="attendance_rate" min="50" max="100" required>
                            </div>
                            <div class="form-group">
                                <label for="predFeedback">Manager Feedback Score (1-10)</label>
                                <input type="number" id="predFeedback" name="feedback_score" min="1" max="10" step="0.1" required>
                            </div>
                            <div class="form-group">
                                <label for="predProjects">Projects Completed (Last Year)</label>
                                <input type="number" id="predProjects" name="projects_completed" min="0" max="20" required>
                            </div>
                        </div>
                        <button type="submit" class="btn-primary">Predict Performance</button>
                    </form>

                    <div id="predictionResult" class="prediction-result" style="display: none;">
                        <h4>Prediction Results</h4>
                        <div class="result-card">
                            <div class="performance-band" id="performanceBand">High Performer</div>
                            <div class="confidence-score" id="confidenceScore">Confidence: 85%</div>
                            <div class="recommendations" id="recommendations">
                                <h5>HR Recommendations:</h5>
                                <ul id="recommendationsList"></ul>
                            </div>
                        </div>
                    </div>
                </div>
            `;

        case 'insights':
            return `
                <div class="dashboard-section">
                    <h3>HR Analytics & Insights</h3>
                    <div class="insights-grid">
                        <div class="insight-card">
                            <h4>Performance Distribution</h4>
                            <canvas id="performanceChart" width="300" height="200"></canvas>
                        </div>
                        <div class="insight-card">
                            <h4>Key Performance Drivers</h4>
                            <canvas id="driversChart" width="300" height="200"></canvas>
                        </div>
                        <div class="insight-card">
                            <h4>Department Performance</h4>
                            <canvas id="departmentChart" width="300" height="200"></canvas>
                        </div>
                        <div class="insight-card">
                            <h4>Model Performance</h4>
                            <div class="model-metrics">
                                <div class="metric">
                                    <span class="metric-value">77%</span>
                                    <span class="metric-label">Accuracy</span>
                                </div>
                                <div class="metric">
                                    <span class="metric-value">74%</span>
                                    <span class="metric-label">Macro F1</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            `;

        case 'profile':
            return `
                <div class="dashboard-section">
                    <h3>My Profile</h3>
                    <div class="profile-info">
                        <div class="profile-header">
                            <div class="profile-avatar">
                                <span>${currentUser.firstName[0]}${currentUser.lastName[0]}</span>
                            </div>
                            <div class="profile-details">
                                <h4>${currentUser.firstName} ${currentUser.lastName}</h4>
                                <p>${currentUser.email}</p>
                                <p><strong>Company:</strong> ${currentUser.company}</p>
                                <p><strong>Member since:</strong> ${new Date(currentUser.createdAt).toLocaleDateString()}</p>
                            </div>
                        </div>

                        <div class="profile-stats">
                            <div class="stat-item">
                                <span class="stat-number">${currentUser.predictions?.length || 0}</span>
                                <span class="stat-label">Predictions Made</span>
                            </div>
                            <div class="stat-item">
                                <span class="stat-number">5</span>
                                <span class="stat-label">Reports Generated</span>
                            </div>
                            <div class="stat-item">
                                <span class="stat-number">12</span>
                                <span class="stat-label">Insights Viewed</span>
                            </div>
                        </div>

                        <div class="profile-actions">
                            <button class="btn-secondary" onclick="exportData()">Export My Data</button>
                            <button class="btn-secondary" onclick="changePassword()">Change Password</button>
                            <button class="btn-primary" onclick="logout()">Logout</button>
                        </div>
                    </div>
                </div>
            `;

        default:
            return '<p>Content not found</p>';
    }
}

function logout() {
    localStorage.removeItem('currentUser');
    updateAuthUI();
    closeDashboard();
    showNotification('Logged out successfully', 'success');
    showSection('home');
}

function handleScroll() {
    const navbar = document.getElementById('navbar');
    if (window.scrollY > 100) {
        navbar.classList.add('scrolled');
    } else {
        navbar.classList.remove('scrolled');
    }
}

function toggleMenu() {
    const navMenu = document.getElementById('navMenu');
    navMenu.classList.toggle('active');
}

function showNotification(message, type) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;

    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 100px;
        right: 20px;
        padding: 1rem 2rem;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        z-index: 3000;
        animation: slideIn 0.3s ease-out;
    `;

    if (type === 'success') {
        notification.style.backgroundColor = '#28a745';
    } else if (type === 'error') {
        notification.style.backgroundColor = '#dc3545';
    } else {
        notification.style.backgroundColor = '#007bff';
    }

    document.body.appendChild(notification);

    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}

function initializeHeroChart() {
    const ctx = document.getElementById('heroChart');
    if (ctx) {
        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['High Performers', 'Medium Performers', 'Low Performers'],
                datasets: [{
                    data: [35, 45, 20],
                    backgroundColor: [
                        '#28a745',
                        '#ffc107',
                        '#dc3545'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
    }
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }

    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }

    .notification {
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }

    .dashboard-section {
        padding: 2rem 0;
    }

    .prediction-form {
        background: #f8f9fa;
        padding: 2rem;
        border-radius: 10px;
        margin: 2rem 0;
    }

    .form-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        gap: 1rem;
        margin-bottom: 2rem;
    }

    .prediction-result {
        margin-top: 2rem;
        padding: 2rem;
        background: white;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }

    .result-card {
        text-align: center;
    }

    .performance-band {
        font-size: 2rem;
        font-weight: bold;
        color: #28a745;
        margin-bottom: 1rem;
        padding: 1rem;
        background: #d4edda;
        border-radius: 10px;
        border: 2px solid #c3e6cb;
    }

    .insights-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 2rem;
        margin-top: 2rem;
    }

    .insight-card {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        text-align: center;
    }

    .profile-info {
        max-width: 600px;
        margin: 0 auto;
    }

    .profile-header {
        display: flex;
        align-items: center;
        gap: 2rem;
        margin-bottom: 2rem;
        padding: 2rem;
        background: white;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }

    .profile-avatar {
        width: 80px;
        height: 80px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 2rem;
        font-weight: bold;
    }

    .profile-stats {
        display: flex;
        justify-content: space-around;
        margin: 2rem 0;
    }

    .stat-item {
        text-align: center;
    }

    .stat-number {
        font-size: 2rem;
        font-weight: bold;
        color: #667eea;
        display: block;
    }

    .stat-label {
        font-size: 0.9rem;
        color: #6c757d;
    }

    .profile-actions {
        display: flex;
        gap: 1rem;
        justify-content: center;
    }
`;
document.head.appendChild(style);

// Initialize dashboard prediction form when loaded
document.addEventListener('click', function(e) {
    if (e.target.id === 'predictionForm') {
        e.target.addEventListener('submit', function(e) {
            e.preventDefault();
            const prediction = generateMockPrediction(new FormData(e.target));
            displayPredictionResults(prediction);
        });
    }
});

function generateMockPrediction(data) {
    // Mock prediction logic
    let score = 0;

    const age = parseInt(data.get('age'));
    if (age >= 25 && age <= 35) score += 20;

    const experience = parseInt(data.get('experience'));
    if (experience >= 5) score += 25;

    const salary = parseInt(data.get('salary'));
    if (salary >= 5000 && salary <= 8000) score += 15;

    const training = parseInt(data.get('training_hours'));
    if (training >= 20) score += 20;

    const attendance = parseInt(data.get('attendance_rate'));
    if (attendance >= 95) score += 20;

    const feedback = parseFloat(data.get('feedback_score'));
    score += feedback * 2;

    const projects = parseInt(data.get('projects_completed'));
    if (projects >= 5) score += 20;

    let band, recommendations, color;
    const confidence = Math.floor(Math.random() * 20) + 80;

    if (score >= 120) {
        band = 'High Performer';
        color = '#28a745';
        recommendations = [
            'Consider for promotion opportunities',
            'Assign leadership roles in projects',
            'Include in high-potential development programs'
        ];
    } else if (score >= 80) {
        band = 'Medium Performer';
        color = '#ffc107';
        recommendations = [
            'Provide additional training opportunities',
            'Set clear performance goals',
            'Schedule regular feedback sessions'
        ];
    } else {
        band = 'Low Performer';
        color = '#dc3545';
        recommendations = [
            'Develop performance improvement plan',
            'Provide coaching and support',
            'Consider additional training resources'
        ];
    }

    return { band, confidence, recommendations, color };
}

function displayPredictionResults(prediction) {
    const resultDiv = document.getElementById('predictionResult');
    const bandDiv = document.getElementById('performanceBand');
    const confidenceDiv = document.getElementById('confidenceScore');
    const recommendationsList = document.getElementById('recommendationsList');

    bandDiv.textContent = prediction.band;
    bandDiv.style.color = prediction.color;
    bandDiv.style.backgroundColor = prediction.color.replace(')', ', 0.1)').replace('rgb', 'rgba');
    bandDiv.style.borderColor = prediction.color;

    confidenceDiv.textContent = `Confidence: ${prediction.confidence}%`;

    recommendationsList.innerHTML = '';
    prediction.recommendations.forEach(rec => {
        const li = document.createElement('li');
        li.textContent = rec;
        recommendationsList.appendChild(li);
    });

    resultDiv.style.display = 'block';
    resultDiv.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function exportData() {
    showNotification('Data export feature coming soon!', 'info');
}

function changePassword() {
    showNotification('Password change feature coming soon!', 'info');
}