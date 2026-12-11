// get the ninja-keys element
const ninja = document.querySelector('ninja-keys');

// add the home and posts menu items
ninja.data = [{
    id: "nav-about",
    title: "About",
    section: "Navigation",
    handler: () => {
      window.location.href = "/";
    },
  },{id: "nav-research",
          title: "Research",
          description: "Peer-reviewed publications by Utsav Akhaury — journal articles, conference proceedings, posters, and talks in deep learning and image restoration.",
          section: "Navigation",
          handler: () => {
            window.location.href = "/publications/";
          },
        },{id: "nav-cv",
          title: "CV",
          description: "Curriculum vitae of Utsav Akhaury — AI Software Engineer at Spot AI and PhD in Physics from EPFL. Experience, education, skills, and awards.",
          section: "Navigation",
          handler: () => {
            window.location.href = "/cv/";
          },
        },{id: "nav-projects",
          title: "Projects",
          description: "Research, open-source, and engineering projects spanning my PhD, internships, and side projects.",
          section: "Navigation",
          handler: () => {
            window.location.href = "/projects/";
          },
        },{id: "nav-music",
          title: "Music",
          description: "Music by Utsav Akhaury — AI software engineer by day, musician by night.",
          section: "Navigation",
          handler: () => {
            window.location.href = "/music/";
          },
        },{id: "nav-notes",
          title: "Notes",
          description: "Music through the lens of physics, math, and AI — in search of a theory of everything.",
          section: "Navigation",
          handler: () => {
            window.location.href = "/notes/";
          },
        },{id: "news-successfully-completed-google-summer-of-code",
          title: 'Successfully completed Google Summer of Code',
          description: "",
          section: "News",},{id: "news-defended-my-phd-at-epfl-dr-status-unlocked",
          title: 'Defended my PhD at EPFL — Dr. status unlocked!',
          description: "",
          section: "News",},{id: "news-joined-spot-ai-as-an-ai-software-engineer",
          title: 'Joined Spot AI as an AI Software Engineer 🎉',
          description: "",
          section: "News",},{id: "notes-4-doors-into-c",
          title: '4 doors into C',
          description: "Lower any note of Ddim7 by a half step and you get a dominant 7th: G7, B♭7, D♭7 or E7. All four open a door into C: the front door, the side door (the tritone sub), the back door, and a secret one.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/4-doors-into-c/";
            },},{id: "notes-how-music-taught-me-hamming-distance",
          title: 'How music taught me Hamming distance',
          description: "Major and minor aren’t two things. They’re two ends of a three-switch board.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/8-flavours-of-major-and-minor/";
            },},{id: "notes-8-things-that-make-me-love-a-song",
          title: '8 things that make me love a song',
          description: "From odd meters to the Beatles’ favourite chromatic slide, these are the 8 musical moves that hook me every time. Every slide shows the notes on a keyboard, so you can play along.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/8-things-that-make-me-love-a-song-instantly/";
            },},{id: "notes-an-optician-for-the-universe",
          title: 'An optician for the universe',
          description: "Telescopes on the ground are short-sighted. My PhD was about building them glasses.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/an-optician-for-the-universe/";
            },},{id: "notes-attention-is-all-your-bass-needs",
          title: 'Attention is all your bass needs',
          description: "That pumping bass in dance music is attention, set by hand.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/attention-is-all-your-bass-needs/";
            },},{id: "notes-diffusion-models-are-filter-sweeps",
          title: 'Diffusion models are filter sweeps',
          description: "One slide in my AI twins post compared diffusion to subtractive synthesis. This is the deep dive.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/diffusion-models-are-filter-sweeps/";
            },},{id: "notes-every-mix-is-a-3d-scene",
          title: 'Every mix is a 3D scene',
          description: "Close your eyes during a song and you can point to where each instrument sits.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/every-mix-is-a-3d-scene/";
            },},{id: "notes-harmonic-minor-s-ladder",
          title: 'Harmonic minor’s ladder',
          description: "Every mode of harmonic minor is an old major-scale mode with one note raised. The star is Phrygian dominant, the sound of flamenco, klezmer and neoclassical metal. I scored each mode’s brightness by adding up its intervals, and the steps come out uneven.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/harmonic-minors-ladder/";
            },},{id: "notes-jazz-is-multi-resolution",
          title: 'Jazz is multi-resolution',
          description: "I used to think jazz never resolves. A physicist changed my mind.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/how-jazz-taught-me-multi-resolution-analysis/";
            },},{id: "notes-how-mp3-taught-me-jpeg",
          title: 'How MP3 taught me JPEG',
          description: "Your music and your photos are compressed with the same trick.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/how-mp3-taught-me-jpeg/";
            },},{id: "notes-how-music-taught-me-gradient-descent",
          title: 'How music taught me gradient descent',
          description: "Why does a resolution feel like coming home? Here’s how an engineer sees it.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/how-music-taught-me-gradient-descent/";
            },},{id: "notes-how-sound-taught-me-pixels",
          title: 'How sound taught me pixels',
          description: "Every plugin in my DAW has a twin in computer vision.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/how-sound-taught-me-pixels/";
            },},{id: "notes-i-accidentally-discovered-a-scale",
          title: 'I accidentally discovered a scale…',
          description: "I flattened Locrian’s 4th one more time, and every note above the root went flat. It sounded broken on its own and gorgeous over the right chord. Turns out it’s the altered scale, the 7th mode of melodic minor.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/i-accidentally-discovered-a-scale/";
            },},{id: "notes-if-astrophysicists-built-guitar-pedals",
          title: 'If astrophysicists built guitar pedals',
          description: "The universe was running effects pedals long before guitars existed.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/if-astrophysicists-built-guitar-pedals/";
            },},{id: "notes-mastering-is-photo-editing",
          title: 'Mastering is photo editing',
          description: "Compression is tone mapping, clipping is blown highlights, EQ is colour grading, loudness normalisation is auto-exposure, and dithering is… dithering.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/mastering-is-photo-editing/";
            },},{id: "notes-music-through-computer-vision",
          title: 'Music, through computer vision',
          description: "To a computer, a song is a picture.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/music-through-computer-vision/";
            },},{id: "notes-negative-harmony",
          title: 'Negative harmony',
          description: "Draw a line between C and G on the circle of fifths and reflect every note across it. G7 becomes Fm6, major becomes minor, and every chord in the key gets a dark twin. Ernst Levy’s idea, made famous by Jacob Collier.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/negative-harmony/";
            },},{id: "notes-your-audio-plugins-copied-physics",
          title: 'Your audio plugins copied physics',
          description: "A passing siren is a Leslie speaker. A swing pushed at just the right moments is a filter’s Q knob. A plucked string is a delay loop. Here are 10 effects the real world applied long before plugins copied them.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/physics-did-it-first/";
            },},{id: "notes-sample-rate-is-resolution",
          title: 'Sample rate is resolution',
          description: "44.1 kHz is a pixel grid for time. Sample too slowly and you get aliasing, the audio version of moiré. Use too few bits and smooth sounds turn into steps, like banding in a sky.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/sample-rate-is-resolution/";
            },},{id: "notes-the-brightness-ladder",
          title: 'The brightness ladder',
          description: "Lydian → Ionian → Mixolydian → Dorian → Aeolian → Phrygian → Locrian. Flatten Locrian’s root and you’re back at Lydian, a half step lower.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/the-brightness-ladder/";
            },},{id: "notes-the-universe-plays-in-tune",
          title: 'The universe plays in tune',
          description: "Octaves, fifths, polyrhythms: the universe uses them too.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/the-universe-plays-in-tune/";
            },},{id: "notes-the-vocoder-started-as-a-phone-trick",
          title: 'The vocoder started as a phone trick',
          description: "The robot voice started as a way to save phone bandwidth.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/the-vocoder-started-as-a-phone-trick/";
            },},{id: "notes-two-mirrors",
          title: 'Two mirrors',
          description: "Mirror 1 flips every switch, from my 8 flavours post. Mirror 2 is negative harmony. Both turn major into minor, but they split on harmonic major: one says Dorian, the other says harmonic minor. On the cube, one is a reflection and the other is a half-turn.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/two-mirrors/";
            },},{id: "notes-your-ai-audio-tools-have-image-twins",
          title: 'Your AI audio tools have image twins',
          description: "The AI that splits your stems also cuts objects out of photos.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/your-ai-audio-tools-have-image-twins/";
            },},{id: "notes-your-favourite-edm-is-full-of-beats",
          title: 'Your favourite EDM is full of beats',
          description: "Strictly, a beat is the pulse you tap your foot to. Physics has a beat of its own: two close pitches swell and fade at the difference between them. Supersaws, detuned basses and kick drums all live on it, and so do piano tuners.",
          section: "Notes",handler: () => {
              window.location.href = "/notes/your-favourite-edm-is-full-of-beats/";
            },},{id: "projects-model-compression-for-multi-modal-identity-recognition",
          title: 'Model compression for multi-modal identity recognition',
          description: "Inception-ResNet-v2 redesigned with 2D separable convolutions — 78% fewer parameters at 95.4% accuracy on images + audio.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/1_project/";
            },},{id: "projects-heatschedule-energy-aware-heating-for-epfl-rooms",
          title: 'HeatSchedule — Energy-aware heating for EPFL rooms',
          description: "A LauzHack 2022 build — a Python framework that schedules room heating from real occupancy data, cutting energy use without compromising comfort.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/2_project/";
            },},{id: "projects-joint-multiband-deconvolution-for-euclid-and-rubin",
          title: 'Joint multiband deconvolution for Euclid and Rubin',
          description: "Jointly deconvolving Rubin r-, i-, and z-band images with Euclid VIS to recover fine structure while preserving band-specific galaxy information.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/3_project/";
            },},{id: "projects-ground-based-deconvolution-with-swin-transformer-unet",
          title: 'Ground-based deconvolution with Swin Transformer UNet',
          description: "A Tikhonov-plus-Swin-UNet pipeline that recovers small galaxy structures from blurred ground-based images.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/4_project/";
            },},{id: "projects-ml-surrogate-for-gprmax",
          title: 'ML surrogate for gprMax',
          description: "An automated gprMax workflow that learns to predict ground-penetrating-radar simulation outputs from randomized model parameters.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/5_project/";
            },},{id: "projects-ska-source-detection",
          title: 'SKA source detection',
          description: "Extended DeepSource to 3D for the Square Kilometre Array&#39;s second Science Data Challenge, training on 60,462 radio sub-cubes.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/6_project/";
            },},{id: "projects-shapenet-shape-aware-galaxy-deconvolution",
          title: 'ShapeNet: shape-aware galaxy deconvolution',
          description: "Shape-aware deep-learning deconvolution for optical and radio galaxy images, evaluated on realistic simulated telescope data.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/7_project/";
            },},{id: "projects-sunet-deconvolution-for-gogreen",
          title: 'SUNet deconvolution for GOGREEN',
          description: "Instrument-specific SUNet models sharpened optical and near-infrared images of z ≈ 1 cluster galaxies for spatially resolved star-formation studies.",
          section: "Projects",handler: () => {
              window.location.href = "/projects/8_project/";
            },},{
        id: 'social-email',
        title: 'email',
        section: 'Socials',
        handler: () => {
          window.open("mailto:%75%74%73%61%76.%61%6B%68%61%75%72%79.%32%30%31%35@%67%6D%61%69%6C.%63%6F%6D", "_blank");
        },
      },{
        id: 'social-github',
        title: 'GitHub',
        section: 'Socials',
        handler: () => {
          window.open("https://github.com/utsav-akhaury", "_blank");
        },
      },{
        id: 'social-linkedin',
        title: 'LinkedIn',
        section: 'Socials',
        handler: () => {
          window.open("https://www.linkedin.com/in/utsav-akhaury", "_blank");
        },
      },{
        id: 'social-scholar',
        title: 'Google Scholar',
        section: 'Socials',
        handler: () => {
          window.open("https://scholar.google.com/citations?user=b-hEyyYAAAAJ", "_blank");
        },
      },{
        id: 'social-orcid',
        title: 'ORCID',
        section: 'Socials',
        handler: () => {
          window.open("https://orcid.org/0000-0002-8474-2575", "_blank");
        },
      },{
        id: 'social-x',
        title: 'X',
        section: 'Socials',
        handler: () => {
          window.open("https://twitter.com/UtsavAkhaury", "_blank");
        },
      },{
      id: 'light-theme',
      title: 'Change theme to light',
      description: 'Change the theme of the site to Light',
      section: 'Theme',
      handler: () => {
        setThemeSetting("light");
      },
    },
    {
      id: 'dark-theme',
      title: 'Change theme to dark',
      description: 'Change the theme of the site to Dark',
      section: 'Theme',
      handler: () => {
        setThemeSetting("dark");
      },
    },
    {
      id: 'system-theme',
      title: 'Use system default theme',
      description: 'Change the theme of the site to System Default',
      section: 'Theme',
      handler: () => {
        setThemeSetting("system");
      },
    },];
