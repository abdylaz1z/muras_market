document.addEventListener('DOMContentLoaded', () => {
  const navToggle = document.getElementById('navToggle');
  const navCollapse = document.getElementById('navCollapse');

  if (navToggle && navCollapse) {
    navToggle.addEventListener('click', () => {
      navCollapse.classList.toggle('is-open');
    });
  }

  // Toggle artisan profile fields on registration form
  const roleInputs = document.querySelectorAll('input[name="role"], select[name="role"]');
  const artisanSection = document.getElementById('artisanFields');

  function syncArtisanSection() {
    if (!artisanSection) return;
    let selectedRole = 'buyer';
    roleInputs.forEach((el) => {
      if (el.type === 'radio' && el.checked) {
        selectedRole = el.value;
      } else if (el.tagName === 'SELECT') {
        selectedRole = el.value;
      }
    });
    artisanSection.style.display = selectedRole === 'artisan' ? 'block' : 'none';
  }

  if (roleInputs.length && artisanSection) {
    roleInputs.forEach((el) => el.addEventListener('change', syncArtisanSection));
    syncArtisanSection();
  }

  // Product gallery thumbnail switcher
  const mainImage = document.getElementById('productMainImage');
  const thumbButtons = document.querySelectorAll('.gallery-thumb');
  if (mainImage && thumbButtons.length) {
    thumbButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const src = btn.getAttribute('data-image-src');
        if (src) {
          mainImage.src = src;
        }
        thumbButtons.forEach((b) => b.classList.remove('is-active'));
        btn.classList.add('is-active');
      });
    });
  }
});
