import React from 'react';
import {C, ThemeName} from './theme';

/**
 * All on-screen text and sample data for the clinic-app reel, per theme.
 * The scenes only lay this out; change words, names and numbers here.
 * Wrap a word in *stars* to colour it with the accent.
 */
export type ClinicContent = {
  hook: {kicker: string; title1: string; title2: string; emoji: string; question: string; qEmojis: [string, string]};
  calls: {tag: string; l1: string; l2: string; callerEmoji: string; callerNote: string; missed: string[]; hand: string; tape: string};
  waiting: {tag: string; l1: string; l2: string; arrivedLabel: string; calledLabel: string; from: [number, number]; to: [number, number];
    big: string; bigSub: string; angryEmoji: string; tape: string};
  records: {tag: string; l1: string; l2: string; header: string; rows: string[]; fileTag: string; fileName: string; hand: string;
    followTitle: string; followSub: string; tape: string};
  system: {title: string; sub: [string, string]; pill: string};
  patient: {title: string; sub: string; heading: string; doctor: string; speciality: string; doctorEmoji: string; days: string[]; slots: string[];
    taken: string[]; pick: string; token: number; startServing: number; minsPerToken: number; hand: string; trip: [string, string]};
  doctor: {title: string; sub: string; name: string; meta: string; emoji: string; tags: [string, string][]; history: [string, string, string][];
    clinic: string; doctorLine: string; rx: string[]; sign: string; sentTitle: string; sentSub: string};
  reception: {title: string; sub: string; heading: string; meta: string; queue: [string, string, string][]; walkIn: [string, string];
    paid: string; callsLabel: string; hand: string};
  reminders: {title: string; sub: string; clinic: string; m1: {tag: string; head: string; body: string; time: string}; m2: {tag: string; head: string; body: string; time: string}};
  owner: {title: string; sub: string; patientsLabel: string; patients: number; earningsLabel: string; earnings: number; barsLabel: string;
    doctors: [string, number][]; barMax: number};
  security: {title: string; sub: string; units: string[]; backupTitle: string; backupSub: string; hand: string};
  cta: {line1: string; line2: string; dm: string; follow: string};
};

const ORANGE: ClinicContent = {
  hook: {kicker: 'For doctors · clinic owners', title1: 'Doctors &', title2: 'clinic owners', emoji: '🏥',
    question: 'Clinic abhi bhi *register* aur *phone* pe?', qEmojis: ['📒', '☎️']},
  calls: {tag: 'Problem 1', l1: 'Phone', l2: 'calls', callerEmoji: '🤒', callerNote: 'Appointment chahiye',
    missed: ['Patient · Mrs. Gupta', 'Patient · Mr. Verma', 'Patient · Rahul S.'], hand: 'receptionist busy...', tape: 'Patient doosre clinic gaya'},
  waiting: {tag: 'Problem 2', l1: 'Waiting', l2: 'room', arrivedLabel: 'Patient aaya', calledLabel: 'Number aaya', from: [9, 0], to: [11, 0],
    big: '2 ghante', bigSub: 'Intezaar', angryEmoji: '😤', tape: 'Gussa clinic pe!'},
  records: {tag: 'Problem 3', l1: 'Parchi &', l2: 'register', header: 'OPD register',
    rows: ['Ramesh K. – fever', 'Sunita – BP', 'Arjun – ???', 'Mrs. Gupta – f/u?', 'Vikram – report?', 'Neha – sugar'],
    fileTag: 'PDF', fileName: 'Report', hand: 'report kahan hai?', followTitle: 'Follow-up', followSub: '12 Nov · missed', tape: 'Patient wapas nahi'},
  system: {title: 'Ek system', sub: ['Chaar hisse, ', 'ek data'], pill: '1 app · 4 roles · real-time sync'},
  patient: {title: 'Patient ke liye', sub: 'Booking + live token', heading: 'Appointment book karein', doctor: 'Dr. Sharma', speciality: 'General Physician',
    doctorEmoji: '👨‍⚕️', days: ['Mon 10', 'Tue 11', 'Wed 12'], slots: ['10:00', '10:15', '10:30', '10:45', '11:00', '11:15', '11:30', '11:45', '12:00'],
    taken: ['10:15', '10:30', '11:30'], pick: '11:00', token: 18, startServing: 15, minsPerToken: 8, hand: 'ghar se tab niklo jab number paas ho', trip: ['🏠', '🏥']},
  doctor: {title: 'Doctor ke liye', sub: 'History + e-prescription', name: 'Ramesh Kumar', meta: '54 yrs · Token #18', emoji: '👨',
    tags: [['BP', C.red], ['Diabetes', C.orange], ['Allergy: none', C.green]],
    history: [['28 Oct', 'Sugar test', 'report.pdf attached'], ['03 Sep', 'BP check', 'BP 140/90'], ['12 Aug', 'Fever', '3 din dawai']],
    clinic: 'City Clinic', doctorLine: 'Dr. Sharma · MBBS', rx: ['Tab. XYZ 500 — 1-0-1 · 5 din', 'Syp. ABC — 10 ml raat', 'Sugar test — 2 hafte baad'],
    sign: 'Dr. Sharma', sentTitle: 'Patient ke phone pe', sentSub: 'Sent · 1 tap'},
  reception: {title: 'Reception', sub: 'Queue + walk-in + payment', heading: 'Aaj ki queue', meta: 'Wed 13 Nov · Dr. Sharma',
    queue: [['#14', 'Sunita', 'In cabin'], ['#15', 'Arjun', 'Waiting'], ['#16', 'Mrs. Gupta', 'Waiting'], ['#17', 'Vikram', 'On the way'], ['#18', 'Ramesh', 'On the way']],
    walkIn: ['#19', 'Walk-in · Pooja'], paid: '₹500 paid · UPI', callsLabel: 'Phone calls', hand: 'apne aap kam'},
  reminders: {title: 'Auto reminders', sub: 'WhatsApp · no manual work', clinic: 'City Clinic',
    m1: {tag: '1 ghanta pehle', head: 'Namaste Ramesh ji', body: 'Aaj 11:00 baje Dr. Sharma ke saath appointment hai. Token #18', time: '10:00 AM'},
    m2: {tag: 'Follow-up date', head: 'Follow-up reminder:', body: 'Kal aapka sugar test aur follow-up hai. Time: 10:30', time: '25 NOV'}},
  owner: {title: 'Owner ke liye', sub: 'Daily report', patientsLabel: 'Aaj ke patients', patients: 64, earningsLabel: 'Aaj ki kamai', earnings: 38400,
    barsLabel: 'Doctor-wise patients', doctors: [['Dr. Sharma', 28], ['Dr. Iyer', 21], ['Dr. Khan', 14]], barMax: 30},
  security: {title: 'Data safe', sub: 'Encrypted · alag · backup', units: ['Clinic A', 'Clinic B', 'Clinic C'], backupTitle: 'Daily backup',
    backupSub: 'Roz 2:00 AM · done ✓', hand: 'patient ka bharosa safe'},
  cta: {line1: 'Aapke clinic ke liye', line2: 'aisa app chahiye?', dm: 'DM "CLINIC"', follow: 'Follow karo!'},
};

const PEHLA: ClinicContent = {
  hook: {kicker: 'Doctor sahab · clinic owners', title1: 'Doctor sahab,', title2: 'ek sawaal', emoji: '🩺',
    question: 'Clinic abhi bhi *diary* aur *WhatsApp* se?', qEmojis: ['📔', '💬']},
  calls: {tag: 'Problem 1', l1: 'Line', l2: 'busy', callerEmoji: '🤕', callerNote: 'Report dikhani hai',
    missed: ['Patient · Kavita J.', 'Patient · Mr. Bansal', 'Patient · Imran K.'], hand: 'ek call, teen miss...', tape: 'Patient kahin aur gaya'},
  waiting: {tag: 'Problem 2', l1: 'Lambi', l2: 'line', arrivedLabel: 'Pahuncha', calledLabel: 'Bulaya gaya', from: [10, 30], to: [12, 15],
    big: '105 min', bigSub: 'Baitha raha', angryEmoji: '😠', tape: 'Agli baar nahi aayega'},
  records: {tag: 'Problem 3', l1: 'Files &', l2: 'diary', header: 'Patient diary',
    rows: ['Kavita – thyroid', 'Bansal ji – knee?', 'Imran – x-ray ???', 'Lata – BP review', 'Rohan – allergy?', 'Meena – sugar'],
    fileTag: 'JPG', fileName: 'X-ray', hand: 'x-ray kidhar gaya?', followTitle: 'Review', followSub: '3 Dec · chhoot gaya', tape: 'Patient lauta hi nahi'},
  system: {title: 'Ek app', sub: ['Chaar panel, ', 'ek hi data'], pill: '1 app · 4 panels · live sync'},
  patient: {title: 'Patient ke liye', sub: 'Slot booking + live queue', heading: 'Slot chuniye', doctor: 'Dr. Ananya Rao', speciality: 'Endocrinologist',
    doctorEmoji: '👩‍⚕️', days: ['Thu 4', 'Fri 5', 'Sat 6'], slots: ['9:30', '9:50', '10:10', '10:30', '10:50', '11:10', '11:30', '11:50', '12:10'],
    taken: ['9:50', '10:10', '11:10'], pick: '10:30', token: 27, startServing: 24, minsPerToken: 6, hand: 'queue ghar baithe dekhiye', trip: ['📱', '🏥']},
  doctor: {title: 'Doctor ke liye', sub: 'Reports + digital Rx', name: 'Kavita Joshi', meta: '38 yrs · Token #27', emoji: '👩',
    tags: [['Thyroid', C.orange], ['Vit D low', C.red], ['Allergy: dust', C.green]],
    history: [['02 Nov', 'Thyroid test', 'TSH 6.2 · report.pdf'], ['18 Sep', 'Follow-up', 'dose badla'], ['30 Jul', 'Pehli visit', 'thakan, weight gain']],
    clinic: 'Sanjeevani Clinic', doctorLine: 'Dr. Ananya Rao · MD', rx: ['Tab. ABC 50 mcg — subah khali pet', 'Vit D3 60K — hafte mein 1', 'TSH test — 6 hafte baad'],
    sign: 'Dr. Rao', sentTitle: 'Patient ke WhatsApp pe', sentSub: 'PDF · 1 tap'},
  reception: {title: 'Reception', sub: 'Queue + walk-in + billing', heading: 'Live queue', meta: 'Fri 5 Dec · Dr. Ananya Rao',
    queue: [['#22', 'Lata', 'In cabin'], ['#23', 'Rohan', 'Waiting'], ['#24', 'Imran', 'Waiting'], ['#25', 'Meena', 'On the way'], ['#26', 'Bansal ji', 'On the way']],
    walkIn: ['#28', 'Walk-in · Farhan'], paid: '₹650 paid · UPI', callsLabel: 'Phone calls', hand: 'aadhe se bhi kam'},
  reminders: {title: 'Auto reminders', sub: 'WhatsApp · apne aap', clinic: 'Sanjeevani Clinic',
    m1: {tag: 'Ek din pehle', head: 'Namaste Kavita ji', body: 'Kal 10:30 baje Dr. Ananya Rao ke saath appointment hai. Token #27', time: '7:00 PM'},
    m2: {tag: 'Review date', head: 'Review reminder:', body: '6 hafte ho gaye. TSH test karwa lijiye, slot book karein?', time: '14 JAN'}},
  owner: {title: 'Owner ke liye', sub: 'Shaam ki report', patientsLabel: 'Aaj ke patients', patients: 87, earningsLabel: 'Aaj ka collection', earnings: 52300,
    barsLabel: 'Doctor-wise load', doctors: [['Dr. Rao', 34], ['Dr. Mehta', 29], ['Dr. Fernandes', 24]], barMax: 40},
  security: {title: 'Data safe', sub: 'Encrypted · branch-wise · backup', units: ['Branch 1', 'Branch 2', 'Branch 3'], backupTitle: 'Auto backup',
    backupSub: 'Roz 3:00 AM · done ✓', hand: 'aapka data, sirf aapka'},
  cta: {line1: 'Apne clinic ke liye', line2: 'aisa app banwana hai?', dm: 'DM "CLINIC"', follow: 'Follow kijiye!'},
};

export const CONTENT: Record<ThemeName, ClinicContent> = {orange: ORANGE, pehla: PEHLA};
export const ContentCtx = React.createContext<ClinicContent>(ORANGE);
export const useContent = () => React.useContext(ContentCtx);

/** Renders text with *starred* words in the accent colour. */
export const Hl: React.FC<{text: string}> = ({text}) => (
  <>
    {text.split(/(\*[^*]+\*)/).map((part, i) =>
      part.startsWith('*') ? <span key={i} style={{color: C.orange}}>{part.slice(1, -1)}</span> : <React.Fragment key={i}>{part}</React.Fragment>,
    )}
  </>
);
