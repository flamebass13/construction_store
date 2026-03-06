/**
 * Construction Store - Main JavaScript
 * Handles modals, forms, animations, and interactivity
 */

// ==================== GLOBAL STATE ====================
let currentModal = null;
let selectedProductId = null;

// ==================== DOM READY ====================
document.addEventListener('DOMContentLoaded', () => {
    initScrollAnimations();
    initSmoothScroll();
    initHeaderScroll();
});

// ==================== SCROLL ANIMATIONS ====================
function initScrollAnimations() {
    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                }
            });
        },
        {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        }
    );

    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });
}

// ==================== SMOOTH SCROLL ====================
function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href === '#') return;
            
            e.preventDefault();
            const target = document.querySelector(href);
            if (target) {
                const headerHeight = document.querySelector('.header').offsetHeight;
                const targetPosition = target.offsetTop - headerHeight;
                
                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });
}

// ==================== HEADER SCROLL ====================
function initHeaderScroll() {
    const header = document.querySelector('.header');
    let lastScroll = 0;

    window.addEventListener('scroll', () => {
        const currentScroll = window.pageYOffset;
        
        if (currentScroll > 100) {
            header.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.15)';
        } else {
            header.style.boxShadow = '';
        }
        
        lastScroll = currentScroll;
    });
}

// ==================== MOBILE MENU ====================
function toggleMobileMenu() {
    const menu = document.getElementById('mobileMenu');
    const btn = document.querySelector('.mobile-menu-btn');
    
    menu.classList.toggle('active');
    btn.classList.toggle('active');
    
    // Prevent body scroll when menu is open
    document.body.style.overflow = menu.classList.contains('active') ? 'hidden' : '';
}

function closeMobileMenu() {
    const menu = document.getElementById('mobileMenu');
    const btn = document.querySelector('.mobile-menu-btn');
    
    menu.classList.remove('active');
    btn.classList.remove('active');
    document.body.style.overflow = '';
}

// ==================== MODAL FUNCTIONS ====================
function openModal(type, productId = null, productName = null) {
    const overlay = document.getElementById('modalOverlay');
    const content = document.getElementById('modalContent');
    
    selectedProductId = productId;
    
    // Generate modal content based on type
    if (type === 'callback') {
        content.innerHTML = getCallbackFormHTML();
    } else if (type === 'order') {
        content.innerHTML = getOrderFormHTML(productName);
    }
    
    overlay.classList.add('active');
    document.body.style.overflow = 'hidden';
    currentModal = type;
    
    // Focus first input
    setTimeout(() => {
        const firstInput = content.querySelector('input');
        if (firstInput) firstInput.focus();
    }, 100);
}

function closeModal() {
    const overlay = document.getElementById('modalOverlay');
    overlay.classList.remove('active');
    document.body.style.overflow = '';
    currentModal = null;
    selectedProductId = null;
}

function closeModalOnOverlay(event) {
    if (event.target === event.currentTarget) {
        closeModal();
    }
}

// Close modal on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && currentModal) {
        closeModal();
    }
});

// ==================== FORM HTML TEMPLATES ====================
function getCallbackFormHTML() {
    return `
        <div class="modal-header">
            <h2 class="modal-title">Заказать звонок</h2>
            <p class="modal-subtitle">Оставьте заявку, и мы перезвоним вам в ближайшее время</p>
        </div>
        <form id="callbackForm" onsubmit="submitCallbackForm(event)">
            <div class="form-group">
                <label class="form-label" for="callbackName">Ваше имя *</label>
                <input type="text" class="form-input" id="callbackName" name="name" 
                       placeholder="Как к вам обращаться?" required minlength="2" maxlength="100">
            </div>
            <div class="form-group">
                <label class="form-label" for="callbackPhone">Телефон *</label>
                <input type="tel" class="form-input" id="callbackPhone" name="phone" 
                       placeholder="+7 (___) ___-__-__" required 
                       pattern="[+]?[0-9\\s\\-\\(\\)]{10,20}">
            </div>
            <button type="submit" class="btn btn-primary btn-full btn-lg">
                Отправить заявку
            </button>
        </form>
    `;
}

function getOrderFormHTML(productName) {
    return `
        <div class="modal-header">
            <h2 class="modal-title">Оставить заявку</h2>
            <p class="modal-subtitle">${productName ? 'На товар: ' + productName : 'Заполните форму ниже'}</p>
        </div>
        <form id="orderForm" onsubmit="submitOrderForm(event)">
            <div class="form-group">
                <label class="form-label" for="orderName">Ваше имя *</label>
                <input type="text" class="form-input" id="orderName" name="name" 
                       placeholder="Как к вам обращаться?" required minlength="2" maxlength="100">
            </div>
            <div class="form-group">
                <label class="form-label" for="orderPhone">Телефон *</label>
                <input type="tel" class="form-input" id="orderPhone" name="phone" 
                       placeholder="+7 (___) ___-__-__" required 
                       pattern="[+]?[0-9\\s\\-\\(\\)]{10,20}">
            </div>
            <button type="submit" class="btn btn-primary btn-full btn-lg">
                Отправить заявку
            </button>
        </form>
    `;
}

function getSuccessHTML(message) {
    return `
        <div class="form-success">
            <div class="form-success-icon">
                <svg viewBox="0 0 24 24" fill="none">
                    <path d="M20 6L9 17L4 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            <h3>Заявка отправлена!</h3>
            <p>${message}</p>
            <button class="btn btn-primary" onclick="closeModal()" style="margin-top: 20px;">
                Закрыть
            </button>
        </div>
    `;
}

// ==================== FORM SUBMISSION ====================
async function submitCallbackForm(event) {
    event.preventDefault();
    
    const form = event.target;
    const name = form.name.value.trim();
    const phone = form.phone.value.trim();
    
    if (!name || !phone) {
        showToast('Пожалуйста, заполните все поля', 'error');
        return;
    }
    
    const submitBtn = form.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Отправка...';
    
    try {
        const response = await fetch('/api/leads', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ name, phone })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            document.getElementById('modalContent').innerHTML = getSuccessHTML(data.message);
        } else {
            throw new Error(data.detail || 'Ошибка отправки');
        }
    } catch (error) {
        showToast(error.message, 'error');
        submitBtn.disabled = false;
        submitBtn.textContent = 'Отправить заявку';
    }
}

async function submitOrderForm(event) {
    event.preventDefault();
    
    const form = event.target;
    const name = form.name.value.trim();
    const phone = form.phone.value.trim();
    
    if (!name || !phone) {
        showToast('Пожалуйста, заполните все поля', 'error');
        return;
    }
    
    const submitBtn = form.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Отправка...';
    
    try {
        const response = await fetch('/api/leads', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                name, 
                phone,
                product_id: selectedProductId 
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            document.getElementById('modalContent').innerHTML = getSuccessHTML(data.message);
        } else {
            throw new Error(data.detail || 'Ошибка отправки');
        }
    } catch (error) {
        showToast(error.message, 'error');
        submitBtn.disabled = false;
        submitBtn.textContent = 'Отправить заявку';
    }
}

// ==================== TOAST NOTIFICATIONS ====================
function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span class="toast-message">${message}</span>`;
    
    container.appendChild(toast);
    
    // Remove toast after 4 seconds
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ==================== PHONE INPUT FORMATTING ====================
document.addEventListener('input', (e) => {
    if (e.target.type === 'tel') {
        let value = e.target.value.replace(/\D/g, '');
        
        if (value.length > 0) {
            if (value[0] === '7' || value[0] === '8') {
                value = value.substring(1);
            }
            
            let formatted = '+7';
            if (value.length > 0) {
                formatted += ' (' + value.substring(0, 3);
            }
            if (value.length > 3) {
                formatted += ') ' + value.substring(3, 6);
            }
            if (value.length > 6) {
                formatted += '-' + value.substring(6, 8);
            }
            if (value.length > 8) {
                formatted += '-' + value.substring(8, 10);
            }
            
            e.target.value = formatted;
        }
    }
});

// ==================== ADMIN FUNCTIONS ====================

// Load products for admin
async function loadAdminProducts() {
    try {
        const response = await fetch('/api/admin/products', {
            headers: getAuthHeaders()
        });
        
        if (response.status === 401) {
            window.location.href = '/admin/login';
            return;
        }
        
        return await response.json();
    } catch (error) {
        console.error('Error loading products:', error);
        return [];
    }
}

// Load leads for admin
async function loadAdminLeads() {
    try {
        const response = await fetch('/api/admin/leads', {
            headers: getAuthHeaders()
        });
        
        if (response.status === 401) {
            window.location.href = '/admin/login';
            return;
        }
        
        return await response.json();
    } catch (error) {
        console.error('Error loading leads:', error);
        return [];
    }
}

// Update lead status
async function updateLeadStatus(leadId, status) {
    try {
        const response = await fetch(`/api/admin/leads/${leadId}`, {
            method: 'PUT',
            headers: {
                ...getAuthHeaders(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ status })
        });
        
        if (response.ok) {
            showToast('Статус обновлен', 'success');
            return true;
        }
        return false;
    } catch (error) {
        showToast('Ошибка обновления', 'error');
        return false;
    }
}

// Delete lead
async function deleteLead(leadId) {
    if (!confirm('Удалить эту заявку?')) return;
    
    try {
        const response = await fetch(`/api/admin/leads/${leadId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });
        
        if (response.ok) {
            showToast('Заявка удалена', 'success');
            return true;
        }
        return false;
    } catch (error) {
        showToast('Ошибка удаления', 'error');
        return false;
    }
}

// Delete product
async function deleteProduct(productId) {
    if (!confirm('Удалить этот товар?')) return;
    
    try {
        const response = await fetch(`/api/admin/products/${productId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });
        
        if (response.ok) {
            showToast('Товар удален', 'success');
            return true;
        }
        return false;
    } catch (error) {
        showToast('Ошибка удаления', 'error');
        return false;
    }
}

// Get auth headers
function getAuthHeaders() {
    const token = localStorage.getItem('access_token');
    return token ? { 'Authorization': `Bearer ${token}` } : {};
}

// Admin login
async function adminLogin(email, password) {
    try {
        const formData = new FormData();
        formData.append('username', email);
        formData.append('password', password);
        
        const response = await fetch('/api/login', {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('access_token', data.access_token);
            window.location.href = '/admin/products';
            return true;
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка авторизации', 'error');
            return false;
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
        return false;
    }
}

// Admin logout
function adminLogout() {
    localStorage.removeItem('access_token');
    window.location.href = '/admin/login';
}

// Format date for display
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Format price for display
function formatPrice(price) {
    return new Intl.NumberFormat('ru-RU').format(price) + ' ₽';
}
