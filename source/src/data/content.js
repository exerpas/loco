// Everything the page says lives here. Facts were checked against the Steam
// page, Steam's own app data and the two Steam announcements on 29 Dec 2026.

export const LINKS = {
  steam: 'https://store.steampowered.com/app/3576920/Loco_Rails_Tails/',
  news: 'https://store.steampowered.com/newshub/app/3576920',
  hub: 'https://steamcommunity.com/app/3576920',
  discussions: 'https://steamcommunity.com/app/3576920/discussions/',
  discord: 'https://discord.gg/KFy8WtQgS',
  x: 'https://x.com/Loco12672021738',
  instagram: 'https://www.instagram.com/hot_potato_games_/',
  tiktok: 'https://www.tiktok.com/@hotpotatogames',
  facebook: 'https://www.facebook.com/profile.php?id=61583541644230',
  email: 'Locodevteam@gmail.com',
}

// The Download button reads its file from index.html (look for LOCO_DOWNLOAD).
export const DOWNLOAD = (typeof window !== 'undefined' && window.LOCO_DOWNLOAD || 'download/LocoRailsAndTails').trim()

// The official MP4, made a little lighter so GitHub accepts it. It is only requested when someone presses play.
export const TRAILER = {
  src: 'visual/trailer/loco-official-trailer.mp4',
  title: 'Official gameplay trailer',
  length: '1:10',
  note: 'The end card shows an earlier date. Steam now lists 2027.',
}

// Order matters: it drives the 3D route, the progress rail and the nav.
export const STATIONS = [
  { id: 'home', nav: 'Home', sign: 'All Aboard' },
  { id: 'about', nav: 'About', sign: 'About' },
  { id: 'modes', nav: 'Game Modes', sign: 'Game Modes' },
  { id: 'gallery', nav: 'Gallery', sign: 'Gallery' },
  { id: 'updates', nav: 'Updates', sign: 'Updates' },
  { id: 'tips', nav: null, sign: 'Tips & Facts' },
  { id: 'community', nav: 'Community', sign: 'Community' },
  { id: 'faq', nav: 'FAQ', sign: 'FAQ' },
]

export const FACTS = [
  { n: '1–4', label: 'players, online or local' },
  { n: '4', label: 'biomes of hand-crafted levels' },
  { n: '11', label: 'languages with full audio' },
  { n: '2027', label: 'planned release on Steam' },
]

export const MECHANICS = [
  { id: 'protect', title: 'Protect the train', text: 'Bandits want what you are hauling. Answer with a cannon, a gatling gun or your bare fists.', alt: 'A rabbit fires a cannon from the sandbagged gun wagon' },
  { id: 'craft', title: 'Gather and craft', text: 'Collect resources along the line and turn them into the items your crew needs next.', alt: 'A beaver works at an anvil in a green clearing, with logs, coal and gold around the bench' },
  { id: 'deliver', title: 'Deliver on time', text: 'Reach the next station before the clock beats you, with all the expected cargo still on board.', alt: 'A raccoon sits on crates beside the locomotive while a big pocket watch counts down' },
  { id: 'medals', title: 'Earn medals', text: 'Sync up, try a new strategy, beat your own time and take home a medal.', alt: 'Bronze, gold and silver medals on striped ribbons' },
]

export const MODES = [
  { id: 'solo', title: 'Single-player', seats: 1, line: 'One hero, one train, every job.', text: 'Take the whole railway on yourself. Steam lists single-player support, so you never have to wait for a full crew.', alt: 'A fox waves from the cab of the locomotive' },
  { id: 'online', title: 'Online co-op', seats: 4, line: 'Same train, different towns.', text: 'Link up over the internet and keep the engine moving together, with up to four players in the crew.', alt: 'A raccoon on a desert train and a rabbit on a snowy one wave across a split picture' },
  { id: 'local', title: 'Local co-op', seats: 4, line: 'One screen, one couch.', text: 'Shared and split-screen play for up to four. Shouting at the person next to you is the fastest way to order more rails.', alt: 'A beaver, a fox, a raccoon and a rabbit share one red couch in a train car' },
]

// Official screenshots. Files live in visual/screenshots as name.webp and name-full.webp
export const SHOTS = [
  { file: 'desert', title: 'Desert line', alt: 'The crew carries coal and track pieces beside a steam engine in a sandy desert' },
  { file: 'ice', title: 'Frozen crossing', alt: 'The train crosses blue ice while the crew lays missing rails between crystals' },
  { file: 'town', title: 'Frontier town', alt: 'Rails run past wooden Wild West buildings as bandits close in' },
  { file: 'swamp', title: 'Swamp run', alt: 'A carnivorous plant snaps at a hero next to a train in green wetland' },
  { file: 'graveyard', title: 'Under attack', alt: 'A crowd of bandits rushes an armoured train among gravestones' },
  { file: 'mine', title: 'Into the mine', alt: 'The crew hauls gold through a dark blue mine with deep green chasms' },
  { file: 'fort', title: 'Old fort', alt: 'A long train rounds a wooden fort in the desert' },
  { file: 'snow', title: 'Snowed in', alt: 'Snow falls on the train between pine trees and frozen ponds' },
  { file: 'loop', title: 'The long loop', alt: 'Track loops around a ranch, a billboard and tall red rocks' },
  { file: 'crossing', title: 'Stone circle', alt: 'Bandits surround the train at a paved circle in the desert' },
  { file: 'station', title: 'Mountain station', alt: 'The train waits at a snowy log station beside fallen rocks' },
  { file: 'oasis', title: 'Oasis canyon', alt: 'The crew loads bottles at a green canyon stop' },
]

export const UPDATES = [
  { date: 'Jul 19, 2026', iso: '2026-07-19', kind: 'Event', title: 'Loco joins Train Fest with a public playtest', text: 'Hot Potato Games opened the game to everyone from July 19 to August 3 and asked players to send in their feedback.', shot: 'swamp', url: LINKS.news },
  { date: 'Feb 17, 2026', iso: '2026-02-17', kind: 'Event', title: 'Galloping into Steam Horse Fest', text: 'The studio put its horse hero in the spotlight for the February 19–23 festival, trailer included.', shot: 'fort', url: LINKS.news },
]

export const CRATES = [
  { kind: 'Tip', title: 'Bring a gamepad', text: 'Steam lists full controller support and recommends a gamepad. A keyboard-only option is there too.' },
  { kind: 'Fun fact', title: 'A horse with its own festival', text: 'The horse hero earned the game a spot in Steam Horse Fest in February 2026.' },
  { kind: 'Tip', title: 'Split the jobs', text: 'Rails, resources and defence all need hands. Agree on who does what before the train leaves.' },
  { kind: 'Fun fact', title: 'A first project', text: 'Loco: Rails & Tails is the debut game of Hot Potato Games, an indie team from Poland.' },
  { kind: 'Tip', title: 'Fists count', text: 'No cannon nearby? No gatling gun? Bare fists are an official way to protect the train.' },
  { kind: 'Fun fact', title: 'Eleven voices', text: 'All 11 supported languages are listed with full audio, from Ukrainian to Japanese.' },
  { kind: 'Tip', title: 'Race yourself', text: 'Medals reward good times, so replay a level with a new plan and shave the seconds off.' },
  { kind: 'Fun fact', title: 'Couch, but far away', text: 'Remote Play Together is supported, so a local session can include friends in other houses.' },
]

export const SOCIALS = [
  { name: 'Discord', url: LINKS.discord, note: 'Find a crew' },
  { name: 'X', url: LINKS.x, note: 'Short dispatches', icon: 'e_key' },
  { name: 'Instagram', url: LINKS.instagram, note: 'Pictures from the line', icon: 'e_camera' },
  { name: 'TikTok', url: LINKS.tiktok, note: 'Chaos in clips', icon: 'e_reel' },
  { name: 'Facebook', url: LINKS.facebook, note: 'Studio page', icon: 'e_house' },
]

export const FAQ = [
  { q: 'When does the game come out?', a: 'Steam shows a planned release of 2027. No exact day has been announced, so the wishlist is the best way to hear about it.' },
  { q: 'Can I play a demo?', a: 'There is no public demo on Steam right now. An open playtest ran from July 19 to August 3, 2026. The Download buttons on this page serve the file the team places there.' },
  { q: 'How many people can play?', a: 'One to four. You can play alone, online with friends, or together on a shared or split screen. Remote Play Together is supported as well.' },
  { q: 'Which platforms are confirmed?', a: 'Windows PC through Steam. No other platform is listed.' },
  { q: 'Do I need a controller?', a: 'No, but it is recommended. Steam lists full controller support plus a keyboard-only option.' },
  { q: 'Which languages are supported?', a: 'English, French, Italian, German, Spanish (Spain), Spanish (Latin America), Japanese, Korean, Polish, Simplified Chinese and Ukrainian. All are listed with interface, audio and subtitles.' },
]

export const SPECS = [
  ['', 'Minimum', 'Recommended'],
  ['System', 'Windows 10', 'Windows 11'],
  ['Processor', 'Core i3-8100 / Ryzen 3 2300U', 'Core i5-11400 / Ryzen 5 3600'],
  ['Memory', '8 GB', '16 GB'],
  ['Graphics', 'Radeon Vega 8 / GTX 950', 'RX 6600 / GTX 1660 Super'],
  ['Storage', '10 GB', '10 GB'],
]
