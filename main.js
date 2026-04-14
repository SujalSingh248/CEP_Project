// Anandwan Print Manager — Main JS

function toggleNav() {
    const menu = document.getElementById('mobileMenu');
    menu.classList.toggle('open');
}

// Auto-close mobile menu on link click
document.querySelectorAll('.mob-link').forEach(link => {
    link.addEventListener('click', () => {
        document.getElementById('mobileMenu').classList.remove('open');
    });
});

// Flash messages auto-hide
const flashes = document.querySelectorAll('.flash');
flashes.forEach(f => {
    setTimeout(() => { f.style.opacity = '0'; f.style.height = '0'; f.style.padding = '0'; }, 3000);
});

// Highlight overdue rows
document.addEventListener('DOMContentLoaded', () => {
    const today = new Date().toISOString().split('T')[0];
    document.querySelectorAll('.deadline-cell').forEach(cell => {
        const deadline = cell.textContent.trim().substring(0, 10);
        if (deadline < today) {
            cell.style.color = '#F5222D';
            cell.style.fontWeight = '700';
        }
    });
});
