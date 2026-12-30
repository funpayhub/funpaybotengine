// Plays an animated SVG with stops.
//
// The SVG is animated with ordinary CSS. The "animation" directive (see conf.py) writes it right in the page,
// inside a <div data-player>. The <metadata> of the SVG says where to stop:
//
//     <svg data-step-time="1500">
//       <metadata>
//         <step at="600"/>
//         <step at="1200" time="2500"/>
//
//     at   - the moment of the animation to stop at, in milliseconds.
//     time - how long to stay there, in milliseconds. A step without it uses data-step-time of the <svg>.
//
// The script knows nothing about what is drawn. It only moves the time of the animation.

const REDUCED_MOTION = matchMedia('(prefers-reduced-motion: reduce)').matches;

const TEXTS = document.documentElement.lang === 'ru'
  ? { back: 'Шаг назад', forward: 'Шаг вперёд', pause: 'Пауза', play: 'Играть' }
  : { back: 'Step back', forward: 'Step forward', pause: 'Pause', play: 'Play' };


class Player {
  constructor(element) {
    // Usually there is one SVG, but it can have a version for narrow screens.
    // It has the same steps, so we always move both, and it doesn't matter which one is visible now.
    const svgs = findSvgs(element);
    this.steps = readSteps(svgs[0]);

    // One object for every CSS animation inside the SVG. We pause them all and set their time ourselves.
    this.animations = svgs.flatMap((svg) => svg.getAnimations({ subtree: true }));
    for (const animation of this.animations) animation.pause();

    this.playing = !REDUCED_MOTION; // false: stay on a step until a button is pressed.
    this.addButtons(element);
    this.restart();

    this.lastFrame = performance.now();
    this.frame(this.lastFrame); // The first frame. It asks for the next one itself.
  }

  restart() {
    this.time = 0;                // The moment of the animation that is on the screen.
    this.target = this.steps[0];  // The step we are going to, or standing on.
    this.moving = true;           // Are we on the way to it?
    this.frozen = 0;              // How long we have been standing on it.
  }

  // The browser calls this before it draws every frame, about 60 times a second.
  frame(now) {
    const passed = now - this.lastFrame;
    this.lastFrame = now;

    if (this.moving) {
      this.move(passed);
    } else if (this.playing) {
      this.frozen += passed;
      if (this.frozen >= this.target.time) this.forward();
    }

    this.updateButtons();
    requestAnimationFrame((now) => this.frame(now)); // Ask for the next frame.
  }

  // Moves the time towards the target: up or down, depending on where the target is.
  move(passed) {
    const left = this.target.at - this.time;

    if (Math.abs(left) <= passed || REDUCED_MOTION) {
      this.time = this.target.at; // Exactly at the step, not a bit further.
      this.moving = false;
      this.frozen = 0;
    } else {
      this.time += Math.sign(left) * passed;
    }

    for (const animation of this.animations) animation.currentTime = this.time;
  }

  // --- Choosing the next target ---

  forward() {
    const next = this.steps.find((step) => step.at > this.time);
    if (next) this.goTo(next);
    else this.restart();
  }

  back() {
    const previous = this.steps.findLast((step) => step.at < this.time);
    if (previous) this.goTo(previous);
  }

  goTo(step) {
    this.target = step;
    this.moving = true;
  }

  // --- Buttons ---

  addButtons(element) {
    const bar = document.createElement('div');
    bar.className = 'player-bar';
    bar.innerHTML = `
      <button type="button" title="${TEXTS.back}">←</button>
      <button type="button"></button>
      <button type="button" title="${TEXTS.forward}">→</button>
      <span></span>
    `;
    element.append(bar);

    const [backButton, playButton, forwardButton] = bar.querySelectorAll('button');
    backButton.onclick = () => this.pressStep(-1);
    playButton.onclick = () => this.togglePlaying();
    forwardButton.onclick = () => this.pressStep(1);
    this.playButton = playButton;
    this.counter = bar.querySelector('span');
  }

  updateButtons() {
    this.playButton.textContent = this.playing ? TEXTS.pause : TEXTS.play;
    this.counter.textContent = `${this.steps.indexOf(this.target) + 1} / ${this.steps.length}`;
  }

  // Pause works at once, even between two steps.
  togglePlaying() {
    this.playing = !this.playing;
    this.moving = this.playing;
  }

  // direction: 1 is forward, -1 is back.
  pressStep(direction) {
    this.playing = false;

    // Clicked again before the move has ended: finish it at once, so fast clicks don't have to wait.
    const movingDirection = Math.sign(this.target.at - this.time);
    if (this.moving && movingDirection === direction) this.time = this.target.at;

    if (direction === 1) this.forward();
    else this.back();
  }
}


// Every SVG is in its own "shadow root". It is a part of the page with a wall around it:
// styles and ids of the SVG can't mix with the ones of the page or of other SVGs.
function findSvgs(element) {
  return Array.from(element.children, (child) => child.shadowRoot.querySelector('svg'));
}


// Turns the <step> tags into a list of objects: [{ at: 0, time: 2200 }, ...]
function readSteps(svg) {
  const steps = [];
  for (const tag of svg.querySelectorAll('metadata step')) {
    steps.push({
      at: Number(tag.getAttribute('at')),
      time: Number(tag.getAttribute('time') ?? svg.dataset.stepTime),
    });
  }
  return steps;
}


// The page has to be read to the end before we look for pictures in it.
document.addEventListener('DOMContentLoaded', () => {
  for (const element of document.querySelectorAll('[data-player]')) new Player(element);
});
