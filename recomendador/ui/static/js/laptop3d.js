import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js';

const host = document.querySelector('#laptop-3d');
const canvas = host?.querySelector('.three-canvas');

if (host && canvas) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  camera.position.set(0, 1.1, 8.5);

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  scene.add(new THREE.HemisphereLight(0xdff3ff, 0x153d68, 2.1));
  const key = new THREE.DirectionalLight(0xffffff, 3.2);
  key.position.set(-3, 5, 7);
  scene.add(key);
  const rim = new THREE.PointLight(0x77c06b, 18, 12);
  rim.position.set(4, 1, 3);
  scene.add(rim);

  const laptop = new THREE.Group();
  laptop.rotation.set(-0.08, -0.42, 0.03);

  const navy = new THREE.MeshStandardMaterial({ color: 0x153d68, metalness: 0.28, roughness: 0.25 });
  const silver = new THREE.MeshStandardMaterial({ color: 0xdce6ed, metalness: 0.72, roughness: 0.22 });
  const green = new THREE.MeshStandardMaterial({ color: 0x77c06b, emissive: 0x315f2e, emissiveIntensity: 0.22, roughness: 0.25 });
  const screen = new THREE.MeshStandardMaterial({ color: 0x102e50, metalness: 0.15, roughness: 0.12, emissive: 0x09233f, emissiveIntensity: 0.8 });

  const lid = new THREE.Mesh(new THREE.BoxGeometry(4.8, 3.15, 0.18), navy);
  lid.position.set(0, 1.7, 0);
  laptop.add(lid);

  const display = new THREE.Mesh(new THREE.PlaneGeometry(4.28, 2.62), screen);
  display.position.set(0, 1.7, 0.101);
  laptop.add(display);

  const glow = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 0.035), green);
  glow.position.set(0, 0.8, 0.12);
  laptop.add(glow);

  const logo = new THREE.Mesh(new THREE.RingGeometry(0.34, 0.38, 32), green);
  logo.position.set(0, 1.75, 0.13);
  laptop.add(logo);

  const base = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.22, 3.45), silver);
  base.position.set(0, -0.12, 0.78);
  base.rotation.x = -0.03;
  laptop.add(base);

  const keyboard = new THREE.Group();
  const keyGeometry = new THREE.BoxGeometry(0.24, 0.025, 0.22);
  for (let row = 0; row < 4; row++) {
    for (let col = 0; col < 12; col++) {
      const key = new THREE.Mesh(keyGeometry, navy);
      key.position.set(-2.05 + col * 0.37, 0.015, -0.3 + row * 0.36);
      keyboard.add(key);
    }
  }
  keyboard.position.set(0, 0.02, 0.78);
  laptop.add(keyboard);

  const trackpad = new THREE.Mesh(new THREE.BoxGeometry(1.25, 0.025, 0.72), new THREE.MeshStandardMaterial({ color: 0xbfcbd5, metalness: 0.15, roughness: 0.38 }));
  trackpad.position.set(0, 0.015, 1.75);
  laptop.add(trackpad);

  scene.add(laptop);

  const particleGeometry = new THREE.BufferGeometry();
  const positions = [];
  for (let i = 0; i < 90; i++) {
    positions.push((Math.random() - 0.5) * 12, (Math.random() - 0.5) * 7, (Math.random() - 0.5) * 5 - 1);
  }
  particleGeometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  const particles = new THREE.Points(particleGeometry, new THREE.PointsMaterial({ color: 0xcce8d2, size: 0.018, transparent: true, opacity: 0.7 }));
  scene.add(particles);

  let pointerX = 0;
  let pointerY = 0;
  host.addEventListener('pointermove', (event) => {
    const rect = host.getBoundingRect?.() || host.getBoundingClientRect();
    pointerX = ((event.clientX - rect.left) / rect.width - 0.5) * 2;
    pointerY = ((event.clientY - rect.top) / rect.height - 0.5) * 2;
  });
  host.addEventListener('pointerleave', () => { pointerX = 0; pointerY = 0; });

  function resize() {
    const width = host.clientWidth;
    const height = host.clientHeight;
    renderer.setSize(width, height, false);
    camera.aspect = width / Math.max(height, 1);
    camera.updateProjectionMatrix();
  }

  let targetRotationY = -0.42;

  const clock = new THREE.Clock();
  let visible = true;
  const observer = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; });
  observer.observe(host);

  function animate() {
    requestAnimationFrame(animate);
    if (!visible) return;
    const elapsed = clock.getElapsedTime();
    laptop.position.y = Math.sin(elapsed * 1.15) * 0.08;
    laptop.rotation.y += (targetRotationY + pointerX * 0.25 - laptop.rotation.y) * 0.035;
    laptop.rotation.x += (-0.08 + pointerY * 0.12 - laptop.rotation.x) * 0.035;
    particles.rotation.y = elapsed * 0.018;
    particles.rotation.x = Math.sin(elapsed * 0.3) * 0.08;
    renderer.render(scene, camera);
  }

  window.addEventListener('resize', resize);
  resize();
  host.classList.add('three-ready');
  animate();

  const perfilesColor = {
    gaming: 0x77C06B,
    diseno: 0x9B7AE6,
    programacion: 0x4CA3D9,
    ingenieria: 0xF0A43C,
    estudios: 0x77C06B,
    multimedia: 0xE58A70,
  };

  document.addEventListener('jm:preferencia', (event) => {
    const { campo, valor } = event.detail;
    if (campo === 'uso' && perfilesColor[valor]) {
      green.color.setHex(perfilesColor[valor]);
      green.emissive.setHex(perfilesColor[valor]);
      rim.color.setHex(perfilesColor[valor]);
    }
    if (campo === 'uso') {
      const usosAngulo = { gaming: -0.62, diseno: -0.18, programacion: 0.08, ingenieria: 0.28, estudios: -0.42, multimedia: -0.52 };
      if (usosAngulo[valor] !== undefined) targetRotationY = usosAngulo[valor];
    }
  });
}
