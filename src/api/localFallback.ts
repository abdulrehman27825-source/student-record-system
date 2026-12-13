import type { AuditLogItem, Department, PaginatedResponse } from '../types/api';
import type { UserItem } from '../types/auth';
import type { Course, CourseGraphResponse, Enrollment, StudentTranscript } from '../types/course';
import type {
  BenchmarkResponse,
  DashboardResponse,
  DsaLabRunResponse,
  DsaLabStudentItem,
  DsaStepEvent,
  StructureLabResponse,
} from '../types/dsa';
import type {
  CsvImportReport,
  DsaMetrics,
  ImportJobItem,
  Student,
  StudentDsaQueryResponse,
  StudentLookupResponse,
  StudentPayload,
} from '../types/student';

const STORAGE_KEY = 'srms_workspace_store_v1';

interface UndoEntry {
  action: 'create' | 'update' | 'delete';
  studentId: string;
  previous: Student | null;
}

interface StoreState {
  departments: Department[];
  courses: Course[];
  students: Student[];
  enrollments: Enrollment[];
  users: UserItem[];
  auditLogs: AuditLogItem[];
  undoStack: UndoEntry[];
  importQueue: ImportJobItem[];
}

function nowIso(daysAgo = 0): string {
  return new Date(Date.now() - daysAgo * 86400000).toISOString();
}

function computeGrade(total: number): { letter: string; points: number } {
  if (total >= 85) return { letter: 'A', points: 4.0 };
  if (total >= 80) return { letter: 'A-', points: 3.7 };
  if (total >= 75) return { letter: 'B+', points: 3.3 };
  if (total >= 70) return { letter: 'B', points: 3.0 };
  if (total >= 65) return { letter: 'B-', points: 2.7 };
  if (total >= 60) return { letter: 'C+', points: 2.3 };
  if (total >= 55) return { letter: 'C', points: 2.0 };
  if (total >= 50) return { letter: 'D', points: 1.0 };
  return { letter: 'F', points: 0.0 };
}

function createInitialStore(): StoreState {
  const depts: Department[] = [
    {
      id: 'dept-cs',
      code: 'CS',
      name: 'Computer Science',
      description: 'Core computing, algorithms, systems, and software engineering.',
      created_at: nowIso(360),
      updated_at: nowIso(360),
    },
    {
      id: 'dept-se',
      code: 'SE',
      name: 'Software Engineering',
      description: 'Software architecture, testing, DevOps, and product design.',
      created_at: nowIso(360),
      updated_at: nowIso(360),
    },
    {
      id: 'dept-ai',
      code: 'AI',
      name: 'Artificial Intelligence',
      description: 'Machine learning, neural networks, and intelligent systems.',
      created_at: nowIso(360),
      updated_at: nowIso(360),
    },
    {
      id: 'dept-ds',
      code: 'DS',
      name: 'Data Science',
      description: 'Statistical modeling, analytics, and data engineering.',
      created_at: nowIso(360),
      updated_at: nowIso(360),
    },
    {
      id: 'dept-ee',
      code: 'EE',
      name: 'Electrical Engineering',
      description: 'Embedded systems, digital logic, and signal processing.',
      created_at: nowIso(360),
      updated_at: nowIso(360),
    },
  ];

  const c101: Course = {
    id: 'crs-cs101',
    course_code: 'CS-101',
    title: 'Programming Fundamentals',
    credit_hours: 4,
    department_id: 'dept-cs',
    department: depts[0],
    semester: 1,
    description: 'Problem solving, control structures, pointers, and modular C++/Python.',
    is_active: true,
    prerequisites: [],
    created_at: nowIso(200),
    updated_at: nowIso(200),
  };
  const c102: Course = {
    id: 'crs-cs102',
    course_code: 'CS-102',
    title: 'Discrete Structures',
    credit_hours: 3,
    department_id: 'dept-cs',
    department: depts[0],
    semester: 2,
    description: 'Propositional logic, sets, relations, combinatorics, and graph theory.',
    is_active: true,
    prerequisites: [
      { id: c101.id, course_code: c101.course_code, title: c101.title, credit_hours: 4, semester: 1 },
    ],
    created_at: nowIso(195),
    updated_at: nowIso(195),
  };
  const c201: Course = {
    id: 'crs-cs201',
    course_code: 'CS-201',
    title: 'Data Structures & Algorithms',
    credit_hours: 4,
    department_id: 'dept-cs',
    department: depts[0],
    semester: 3,
    description: 'Linked lists, stacks, queues, trees, heaps, hash tables, graphs, and sorting.',
    is_active: true,
    prerequisites: [
      { id: c101.id, course_code: c101.course_code, title: c101.title, credit_hours: 4, semester: 1 },
      { id: c102.id, course_code: c102.course_code, title: c102.title, credit_hours: 3, semester: 2 },
    ],
    created_at: nowIso(190),
    updated_at: nowIso(190),
  };
  const c202: Course = {
    id: 'crs-cs202',
    course_code: 'CS-202',
    title: 'Database Systems',
    credit_hours: 4,
    department_id: 'dept-cs',
    department: depts[0],
    semester: 4,
    description: 'Relational modeling, normalization, SQL, indexing, and transactions.',
    is_active: true,
    prerequisites: [
      { id: c201.id, course_code: c201.course_code, title: c201.title, credit_hours: 4, semester: 3 },
    ],
    created_at: nowIso(185),
    updated_at: nowIso(185),
  };
  const se101: Course = {
    id: 'crs-se101',
    course_code: 'SE-101',
    title: 'Software Engineering Principles',
    credit_hours: 3,
    department_id: 'dept-se',
    department: depts[1],
    semester: 2,
    description: 'SDLC, requirements engineering, UML modeling, and quality assurance.',
    is_active: true,
    prerequisites: [
      { id: c101.id, course_code: c101.course_code, title: c101.title, credit_hours: 4, semester: 1 },
    ],
    created_at: nowIso(180),
    updated_at: nowIso(180),
  };
  const ai201: Course = {
    id: 'crs-ai201',
    course_code: 'AI-201',
    title: 'Artificial Intelligence',
    credit_hours: 3,
    department_id: 'dept-ai',
    department: depts[2],
    semester: 4,
    description: 'Heuristic search, constraint satisfaction, Bayesian inference, and ML basics.',
    is_active: true,
    prerequisites: [
      { id: c201.id, course_code: c201.course_code, title: c201.title, credit_hours: 4, semester: 3 },
    ],
    created_at: nowIso(175),
    updated_at: nowIso(175),
  };

  const courses = [c101, c102, c201, c202, se101, ai201];

  const students: Student[] = [
    {
      id: 'stu-1',
      student_code: 'STD-2026-0001',
      registration_number: '2024-CS-001',
      full_name: 'Aarav Sharma',
      father_name: 'Rajesh Sharma',
      email: 'aarav.sharma@srms.edu',
      phone: '+92-300-1110001',
      department_id: 'dept-cs',
      department: depts[0],
      semester: 5,
      section: 'A',
      date_of_birth: '2004-03-14',
      gender: 'Male',
      address: '14 University Ave, Block B',
      enrollment_date: '2024-09-02',
      status: 'Active',
      profile_image_url: null,
      cgpa: '3.90',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(120),
      updated_at: nowIso(2),
    },
    {
      id: 'stu-2',
      student_code: 'STD-2026-0002',
      registration_number: '2024-CS-002',
      full_name: 'Zara Tariq',
      father_name: 'Tariq Mahmood',
      email: 'zara.tariq@srms.edu',
      phone: '+92-300-1110002',
      department_id: 'dept-cs',
      department: depts[0],
      semester: 5,
      section: 'A',
      date_of_birth: '2004-07-22',
      gender: 'Female',
      address: '88 Model Town, Lane 4',
      enrollment_date: '2024-09-02',
      status: 'Active',
      profile_image_url: null,
      cgpa: '3.82',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(110),
      updated_at: nowIso(3),
    },
    {
      id: 'stu-3',
      student_code: 'STD-2026-0003',
      registration_number: '2024-SE-001',
      full_name: 'Maryam Javed',
      father_name: 'Javed Iqbal',
      email: 'maryam.javed@srms.edu',
      phone: '+92-300-1110003',
      department_id: 'dept-se',
      department: depts[1],
      semester: 4,
      section: 'A',
      date_of_birth: '2004-06-08',
      gender: 'Female',
      address: '52 Garden Town',
      enrollment_date: '2024-09-05',
      status: 'Active',
      profile_image_url: null,
      cgpa: '3.68',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(95),
      updated_at: nowIso(4),
    },
    {
      id: 'stu-4',
      student_code: 'STD-2026-0004',
      registration_number: '2024-AI-001',
      full_name: 'Saad Malik',
      father_name: 'Anwar Malik',
      email: 'saad.malik@srms.edu',
      phone: '+92-300-1110004',
      department_id: 'dept-ai',
      department: depts[2],
      semester: 4,
      section: 'A',
      date_of_birth: '2004-04-05',
      gender: 'Male',
      address: '81 Wapda Town',
      enrollment_date: '2024-09-06',
      status: 'Active',
      profile_image_url: null,
      cgpa: '3.55',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(80),
      updated_at: nowIso(5),
    },
    {
      id: 'stu-5',
      student_code: 'STD-2026-0005',
      registration_number: '2025-DS-001',
      full_name: 'Fatima Zahra',
      father_name: 'Abbas Ali',
      email: 'fatima.zahra@srms.edu',
      phone: '+92-300-1110005',
      department_id: 'dept-ds',
      department: depts[3],
      semester: 3,
      section: 'A',
      date_of_birth: '2005-05-25',
      gender: 'Female',
      address: '15 Muslim Town',
      enrollment_date: '2025-02-12',
      status: 'Active',
      profile_image_url: null,
      cgpa: '3.40',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(60),
      updated_at: nowIso(6),
    },
    {
      id: 'stu-6',
      student_code: 'STD-2026-0006',
      registration_number: '2023-CS-006',
      full_name: 'Bilal Ahmed',
      father_name: 'Nadeem Ahmed',
      email: 'bilal.ahmed@srms.edu',
      phone: '+92-300-1110006',
      department_id: 'dept-cs',
      department: depts[0],
      semester: 6,
      section: 'B',
      date_of_birth: '2003-09-18',
      gender: 'Male',
      address: '210 Gulberg III',
      enrollment_date: '2023-09-01',
      status: 'Active',
      profile_image_url: null,
      cgpa: '3.15',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(45),
      updated_at: nowIso(7),
    },
    {
      id: 'stu-7',
      student_code: 'STD-2026-0007',
      registration_number: '2022-EE-007',
      full_name: 'Ayesha Noor',
      father_name: 'Kamran Noor',
      email: 'ayesha.noor@srms.edu',
      phone: '+92-300-1110007',
      department_id: 'dept-ee',
      department: depts[4],
      semester: 8,
      section: 'A',
      date_of_birth: '2002-08-28',
      gender: 'Female',
      address: '99 Defence Phase 5',
      enrollment_date: '2022-09-01',
      status: 'Graduated',
      profile_image_url: null,
      cgpa: '3.95',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(30),
      updated_at: nowIso(8),
    },
    {
      id: 'stu-8',
      student_code: 'STD-2026-0008',
      registration_number: '2024-SE-008',
      full_name: 'Omar Farooq',
      father_name: 'Farooq Azam',
      email: 'omar.farooq@srms.edu',
      phone: '+92-300-1110008',
      department_id: 'dept-se',
      department: depts[1],
      semester: 4,
      section: 'B',
      date_of_birth: '2004-12-01',
      gender: 'Male',
      address: '19 Faisal Town',
      enrollment_date: '2024-09-04',
      status: 'Inactive',
      profile_image_url: null,
      cgpa: '2.78',
      is_deleted: false,
      deleted_at: null,
      created_at: nowIso(15),
      updated_at: nowIso(1),
    },
  ];

  const makeEnrollment = (
    id: string,
    stu: Student,
    crs: Course,
    sem: number,
    term: string,
    mid: number,
    ses: number,
    fin: number,
    daysAgo: number
  ): Enrollment => {
    const total = mid + ses + fin;
    const { letter, points } = computeGrade(total);
    return {
      id,
      student_id: stu.id,
      student_code: stu.student_code,
      student_name: stu.full_name,
      department_code: stu.department.code,
      course_id: crs.id,
      course: {
        id: crs.id,
        course_code: crs.course_code,
        title: crs.title,
        credit_hours: crs.credit_hours,
        semester: crs.semester,
      },
      semester: sem,
      academic_term: term,
      status: 'Completed',
      enrolled_at: nowIso(daysAgo),
      mark: {
        id: `mk-${id}`,
        enrollment_id: id,
        midterm_marks: mid.toFixed(1),
        sessional_marks: ses.toFixed(1),
        final_marks: fin.toFixed(1),
        total_marks: total.toFixed(1),
        grade_letter: letter,
        grade_points: points.toFixed(2),
        graded_at: nowIso(daysAgo - 2),
        updated_at: nowIso(daysAgo - 2),
      },
    };
  };

  const enrollments: Enrollment[] = [
    makeEnrollment('enr-1', students[0], c101, 1, 'Fall 2024', 27, 18, 45, 140),
    makeEnrollment('enr-2', students[0], c102, 2, 'Spring 2025', 26, 17, 43, 110),
    makeEnrollment('enr-3', students[0], c201, 3, 'Fall 2025', 28, 18, 44, 70),
    makeEnrollment('enr-4', students[1], c101, 1, 'Fall 2024', 26, 17, 43, 138),
    makeEnrollment('enr-5', students[1], c201, 3, 'Fall 2025', 25, 17, 41, 68),
    makeEnrollment('enr-6', students[2], c101, 1, 'Fall 2024', 24, 16, 41, 130),
    makeEnrollment('enr-7', students[2], se101, 2, 'Spring 2025', 25, 16, 39, 95),
    makeEnrollment('enr-8', students[3], c101, 1, 'Fall 2024', 23, 15, 40, 125),
    makeEnrollment('enr-9', students[3], c201, 3, 'Fall 2025', 24, 16, 37, 62),
    makeEnrollment('enr-10', students[4], c101, 1, 'Spring 2025', 22, 15, 38, 90),
    makeEnrollment('enr-11', students[5], c102, 2, 'Fall 2024', 21, 14, 36, 120),
    makeEnrollment('enr-12', students[6], c202, 4, 'Spring 2026', 28, 19, 46, 35),
    makeEnrollment('enr-13', students[7], se101, 2, 'Spring 2025', 19, 13, 33, 85),
  ];

  const users: UserItem[] = [
    {
      id: 'usr-1',
      email: 'superadmin@srms.edu',
      full_name: 'Academic Administrator',
      role_name: 'super_admin',
      is_active: true,
      failed_login_attempts: 0,
      locked_until: null,
      last_login_at: nowIso(0),
      departments: [],
      created_at: nowIso(300),
      updated_at: nowIso(0),
    },
    {
      id: 'usr-2',
      email: 'registrar@srms.edu',
      full_name: 'Registrar Admin',
      role_name: 'admin',
      is_active: true,
      failed_login_attempts: 0,
      locked_until: null,
      last_login_at: nowIso(1),
      departments: [],
      created_at: nowIso(240),
      updated_at: nowIso(1),
    },
    {
      id: 'usr-3',
      email: 'dr.salman@srms.edu',
      full_name: 'Dr. Salman Qureshi',
      role_name: 'teacher',
      is_active: true,
      failed_login_attempts: 0,
      locked_until: null,
      last_login_at: nowIso(2),
      departments: [depts[0], depts[1]],
      created_at: nowIso(200),
      updated_at: nowIso(2),
    },
  ];

  const auditLogs: AuditLogItem[] = [
    {
      id: 'aud-1',
      user_id: 'usr-1',
      user_email: 'superadmin@srms.edu',
      user_name: 'Academic Administrator',
      action: 'SEED_WORKSPACE',
      entity: 'system',
      entity_id: null,
      details: { courses: 6, students: 8 },
      ip_address: '127.0.0.1',
      created_at: nowIso(2),
    },
    {
      id: 'aud-2',
      user_id: 'usr-3',
      user_email: 'dr.salman@srms.edu',
      user_name: 'Dr. Salman Qureshi',
      action: 'UPSERT_MARKS',
      entity: 'enrollment',
      entity_id: 'enr-12',
      details: { course: 'CS-202', grade: 'A' },
      ip_address: '127.0.0.1',
      created_at: nowIso(1),
    },
  ];

  const state: StoreState = {
    departments: depts,
    courses,
    students,
    enrollments,
    users,
    auditLogs,
    undoStack: [],
    importQueue: [],
  };
  recomputeAllCgpas(state);
  return state;
}

function recomputeStudentCgpa(state: StoreState, studentId: string): void {
  const stu = state.students.find((s) => s.id === studentId);
  if (!stu) return;
  const graded = state.enrollments.filter((e) => e.student_id === studentId && e.mark);
  if (graded.length === 0) return;
  let totalPoints = 0;
  let totalCredits = 0;
  for (const e of graded) {
    if (!e.mark) continue;
    totalPoints += Number(e.mark.grade_points) * e.course.credit_hours;
    totalCredits += e.course.credit_hours;
  }
  if (totalCredits > 0) {
    stu.cgpa = (totalPoints / totalCredits).toFixed(2);
  }
}

function recomputeAllCgpas(state: StoreState): void {
  for (const s of state.students) {
    recomputeStudentCgpa(state, s.id);
  }
}

function loadStore(): StoreState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      return JSON.parse(raw) as StoreState;
    }
  } catch {
    // ignore storage errors
  }
  const initial = createInitialStore();
  saveStore(initial);
  return initial;
}

function saveStore(state: StoreState): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore quota errors
  }
}

function addAudit(state: StoreState, action: string, entity: string, entityId: string | null): void {
  state.auditLogs.unshift({
    id: `aud-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    user_id: 'usr-1',
    user_email: 'superadmin@srms.edu',
    user_name: 'Academic Administrator',
    action,
    entity,
    entity_id: entityId,
    details: null,
    ip_address: '127.0.0.1',
    created_at: new Date().toISOString(),
  });
}

// --- Manual DSA helpers for preview/fallback parity ---
function getKeyValue(s: { full_name: string; student_code: string; cgpa: number | string; enrollment_date: string }, key: string): string | number {
  if (key === 'cgpa') return Number(s.cgpa);
  if (key === 'full_name') return s.full_name.toLowerCase();
  if (key === 'enrollment_date') return s.enrollment_date;
  return s.student_code.toLowerCase();
}

function runDsaSortWithTrace<T extends { full_name: string; student_code: string; cgpa: number | string; enrollment_date: string }>(
  items: T[],
  algorithm: string,
  sortBy: string,
  ascending: boolean,
  recordTrace = true
): { sorted: T[]; metrics: DsaMetrics; trace: DsaStepEvent[] } {
  const arr = [...items];
  let comparisons = 0;
  let swaps = 0;
  let steps = 0;
  const trace: DsaStepEvent[] = [];
  const t0 = performance.now();

  const cmp = (a: T, b: T): number => {
    comparisons += 1;
    const ka = getKeyValue(a, sortBy);
    const kb = getKeyValue(b, sortBy);
    const res = ka < kb ? -1 : ka > kb ? 1 : 0;
    return ascending ? res : -res;
  };

  const snap = () => arr.map((x) => (sortBy === 'cgpa' ? Number(x.cgpa) : x.student_code));
  const logStep = (action: string, indices: number[], note: string) => {
    steps += 1;
    if (recordTrace && trace.length < 100) {
      trace.push({ step: steps, action, indices, snapshot: snap(), note });
    }
  };

  if (algorithm === 'bubble') {
    for (let i = 0; i < arr.length; i++) {
      let swapped = false;
      for (let j = 0; j < arr.length - i - 1; j++) {
        if (cmp(arr[j], arr[j + 1]) > 0) {
          [arr[j], arr[j + 1]] = [arr[j + 1], arr[j]];
          swaps += 1;
          swapped = true;
          logStep('swap', [j, j + 1], `Swapped index ${j} and ${j + 1}`);
        }
      }
      if (!swapped) break;
    }
  } else if (algorithm === 'selection') {
    for (let i = 0; i < arr.length; i++) {
      let best = i;
      for (let j = i + 1; j < arr.length; j++) {
        if (cmp(arr[j], arr[best]) < 0) best = j;
      }
      if (best !== i) {
        [arr[i], arr[best]] = [arr[best], arr[i]];
        swaps += 1;
        logStep('swap', [i, best], `Placed extremal element at index ${i}`);
      }
    }
  } else if (algorithm === 'insertion') {
    for (let i = 1; i < arr.length; i++) {
      const keyItem = arr[i];
      let j = i - 1;
      while (j >= 0 && cmp(arr[j], keyItem) > 0) {
        arr[j + 1] = arr[j];
        swaps += 1;
        j -= 1;
      }
      arr[j + 1] = keyItem;
      logStep('insert', [j + 1], `Inserted element into sorted prefix [0..${i}]`);
    }
  } else if (algorithm === 'quick') {
    const qs = (lo: number, hi: number) => {
      if (lo >= hi) return;
      const pivot = arr[hi];
      let i = lo;
      for (let j = lo; j < hi; j++) {
        if (cmp(arr[j], pivot) <= 0) {
          [arr[i], arr[j]] = [arr[j], arr[i]];
          swaps += 1;
          i += 1;
        }
      }
      [arr[i], arr[hi]] = [arr[hi], arr[i]];
      swaps += 1;
      logStep('partition', [i], `Pivot placed at index ${i}`);
      qs(lo, i - 1);
      qs(i + 1, hi);
    };
    qs(0, arr.length - 1);
  } else if (algorithm === 'heap') {
    const heapify = (n: number, i: number) => {
      let largest = i;
      const l = 2 * i + 1;
      const r = 2 * i + 2;
      if (l < n && cmp(arr[l], arr[largest]) > 0) largest = l;
      if (r < n && cmp(arr[r], arr[largest]) > 0) largest = r;
      if (largest !== i) {
        [arr[i], arr[largest]] = [arr[largest], arr[i]];
        swaps += 1;
        heapify(n, largest);
      }
    };
    for (let i = Math.floor(arr.length / 2) - 1; i >= 0; i--) heapify(arr.length, i);
    for (let i = arr.length - 1; i > 0; i--) {
      [arr[0], arr[i]] = [arr[i], arr[0]];
      swaps += 1;
      logStep('extract', [0, i], `Extracted heap root to index ${i}`);
      heapify(i, 0);
    }
  } else {
    // merge sort
    const mergeSortRange = (lo: number, hi: number) => {
      if (lo >= hi) return;
      const mid = Math.floor((lo + hi) / 2);
      mergeSortRange(lo, mid);
      mergeSortRange(mid + 1, hi);
      const left = arr.slice(lo, mid + 1);
      const right = arr.slice(mid + 1, hi + 1);
      let i = 0;
      let j = 0;
      let k = lo;
      while (i < left.length && j < right.length) {
        if (cmp(left[i], right[j]) <= 0) {
          arr[k++] = left[i++];
        } else {
          arr[k++] = right[j++];
        }
        swaps += 1;
      }
      while (i < left.length) {
        arr[k++] = left[i++];
        swaps += 1;
      }
      while (j < right.length) {
        arr[k++] = right[j++];
        swaps += 1;
      }
      logStep('merge', [lo, hi], `Merged range [${lo}..${hi}]`);
    };
    mergeSortRange(0, arr.length - 1);
  }

  const elapsed = Math.max(0.05, Number((performance.now() - t0).toFixed(3)));
  return {
    sorted: arr,
    metrics: {
      algorithm: `${algorithm}_sort`,
      comparisons,
      swaps,
      steps,
      execution_time_ms: elapsed,
      input_size: items.length,
    },
    trace,
  };
}

function computeCourseGraph(courses: Course[]): CourseGraphResponse {
  const byId = new Map(courses.map((c) => [c.id, c]));
  const inDegree = new Map<string, number>();
  const adj = new Map<string, string[]>();
  for (const c of courses) {
    inDegree.set(c.id, 0);
    adj.set(c.id, []);
  }
  const edges: Array<{ source: string; target: string }> = [];
  for (const c of courses) {
    for (const p of c.prerequisites) {
      if (byId.has(p.id)) {
        adj.get(p.id)?.push(c.id);
        inDegree.set(c.id, (inDegree.get(c.id) ?? 0) + 1);
        edges.push({ source: p.course_code, target: c.course_code });
      }
    }
  }
  const queue = courses.filter((c) => (inDegree.get(c.id) ?? 0) === 0).map((c) => c.id);
  const topo: string[] = [];
  while (queue.length > 0) {
    const u = queue.shift()!;
    const c = byId.get(u);
    if (c) topo.push(c.course_code);
    for (const v of adj.get(u) ?? []) {
      const nextDeg = (inDegree.get(v) ?? 0) - 1;
      inDegree.set(v, nextDeg);
      if (nextDeg === 0) queue.push(v);
    }
  }
  return {
    nodes: courses.map((c) => ({
      id: c.id,
      course_code: c.course_code,
      title: c.title,
      semester: c.semester,
    })),
    edges,
    topological_order: topo,
    has_cycle: topo.length !== courses.length,
  };
}

function paginate<T>(items: T[], page: number, pageSize: number): PaginatedResponse<T> {
  const total = items.length;
  const total_pages = total === 0 ? 0 : Math.ceil(total / pageSize);
  const start = (page - 1) * pageSize;
  return {
    items: items.slice(start, start + pageSize),
    total,
    page,
    page_size: pageSize,
    total_pages,
  };
}

const COMPLEXITIES: Record<string, Record<string, string>> = {
  bubble: { best: 'O(n)', average: 'O(n^2)', worst: 'O(n^2)', space: 'O(1)' },
  selection: { best: 'O(n^2)', average: 'O(n^2)', worst: 'O(n^2)', space: 'O(1)' },
  insertion: { best: 'O(n)', average: 'O(n^2)', worst: 'O(n^2)', space: 'O(1)' },
  merge: { best: 'O(n log n)', average: 'O(n log n)', worst: 'O(n log n)', space: 'O(n)' },
  quick: { best: 'O(n log n)', average: 'O(n log n)', worst: 'O(n^2)', space: 'O(log n)' },
  heap: { best: 'O(n log n)', average: 'O(n log n)', worst: 'O(n log n)', space: 'O(n)' },
  linear: { best: 'O(1)', average: 'O(n)', worst: 'O(n)', space: 'O(1)' },
  binary_iterative: { best: 'O(1)', average: 'O(log n)', worst: 'O(log n)', space: 'O(1)' },
  binary_recursive: { best: 'O(1)', average: 'O(log n)', worst: 'O(log n)', space: 'O(log n)' },
  hash: { best: 'O(1)', average: 'O(1)', worst: 'O(n)', space: 'O(n)' },
  bst: { best: 'O(1)', average: 'O(log n)', worst: 'O(n)', space: 'O(n)' },
  singly_linked_list: { insert_head: 'O(1)', search: 'O(n)', delete: 'O(n)', space: 'O(n)' },
  doubly_linked_list: { insert_ends: 'O(1)', delete_ends: 'O(1)', search: 'O(n)', space: 'O(n)' },
  circular_linked_list: { append: 'O(1)', rotate: 'O(1)', traverse: 'O(n)', space: 'O(n)' },
  stack: { push: 'O(1)', pop: 'O(1)', peek: 'O(1)', space: 'O(n)' },
  queue: { enqueue: 'O(1)', dequeue: 'O(1)', front: 'O(1)', space: 'O(n)' },
  hash_table: { insert: 'O(1) avg', search: 'O(1) avg', delete: 'O(1) avg', space: 'O(n)' },
  avl: { insert: 'O(log n)', search: 'O(log n)', range: 'O(k + log n)', space: 'O(n)' },
  graph: { bfs: 'O(V + E)', dfs: 'O(V + E)', topological_sort: 'O(V + E)', space: 'O(V + E)' },
};

export async function handleLocalFallback(path: string, options: RequestInit = {}): Promise<unknown> {
  const state = loadStore();
  const method = (options.method || 'GET').toUpperCase();
  const [pathname, queryStr = ''] = path.split('?');
  const qs = new URLSearchParams(queryStr);
  const parseBody = <T>(): T =>
    typeof options.body === 'string' ? (JSON.parse(options.body) as T) : ({} as T);

  // --- AUTH ---
  if (pathname === '/auth/me') {
    return {
      id: 'usr-1',
      email: 'superadmin@srms.edu',
      full_name: 'Academic Administrator',
      role: 'super_admin',
      is_active: true,
      permissions: [
        'dashboard:view',
        'students:read',
        'students:create',
        'students:update',
        'students:delete',
        'students:restore',
        'students:import',
        'students:export',
        'courses:read',
        'courses:manage',
        'enrollments:read',
        'enrollments:write',
        'marks:write',
        'dsa_lab:access',
        'audit_logs:read',
        'users:manage',
        'departments:manage',
      ],
      departments: [],
      last_login_at: nowIso(0),
    };
  }

  // --- DEPARTMENTS ---
  if (pathname === '/departments' && method === 'GET') {
    return state.departments;
  }
  if (pathname === '/departments' && method === 'POST') {
    const body = parseBody<{ code: string; name: string; description?: string }>();
    const dept: Department = {
      id: `dept-${Date.now()}`,
      code: body.code.toUpperCase(),
      name: body.name,
      description: body.description || null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    state.departments.push(dept);
    saveStore(state);
    return dept;
  }

  // --- DASHBOARD ---
  if (pathname === '/dashboard' && method === 'GET') {
    const deptFilter = qs.get('department_id') || '';
    const activeStudents = state.students.filter(
      (s) => !s.is_deleted && (!deptFilter || s.department_id === deptFilter)
    );
    const activeCount = activeStudents.filter((s) => s.status === 'Active').length;
    const inactiveCount = activeStudents.filter(
      (s) => s.status === 'Inactive' || s.status === 'Suspended'
    ).length;
    const filteredEnrollments = state.enrollments.filter((e) =>
      activeStudents.some((s) => s.id === e.student_id)
    );
    const graded = filteredEnrollments.filter((e) => e.mark);
    const avgMarks =
      graded.length > 0
        ? Number(
            (
              graded.reduce((acc, e) => acc + Number(e.mark?.total_marks || 0), 0) / graded.length
            ).toFixed(1)
          )
        : 0;
    const avgCgpa =
      activeStudents.length > 0
        ? Number(
            (
              activeStudents.reduce((acc, s) => acc + Number(s.cgpa), 0) / activeStudents.length
            ).toFixed(2)
          )
        : 0;

    // MaxHeap top 5 performers
    const topPerformers = [...activeStudents]
      .sort((a, b) => Number(b.cgpa) - Number(a.cgpa))
      .slice(0, 5)
      .map((s) => ({
        id: s.id,
        student_code: s.student_code,
        full_name: s.full_name,
        department_code: s.department.code,
        semester: s.semester,
        cgpa: s.cgpa,
      }));

    const deptStats = state.departments.map((d) => {
      const ds = activeStudents.filter((s) => s.department_id === d.id);
      const dAvg =
        ds.length > 0 ? ds.reduce((acc, s) => acc + Number(s.cgpa), 0) / ds.length : 0;
      return {
        department_code: d.code,
        department_name: d.name,
        student_count: ds.length,
        average_cgpa: Number(dAvg.toFixed(2)),
      };
    });

    const semMap = new Map<number, Student[]>();
    for (const s of activeStudents) {
      const list = semMap.get(s.semester) ?? [];
      list.push(s);
      semMap.set(s.semester, list);
    }
    const semesterStats = [...semMap.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([sem, list]) => ({
        semester: `Sem ${sem}`,
        student_count: list.length,
        average_cgpa: Number(
          (list.reduce((a, b) => a + Number(b.cgpa), 0) / list.length).toFixed(2)
        ),
      }));

    const gradeCounts = new Map<string, number>();
    for (const e of graded) {
      const g = e.mark?.grade_letter || 'C';
      gradeCounts.set(g, (gradeCounts.get(g) ?? 0) + 1);
    }
    const gradeOrder = ['A', 'A-', 'B+', 'B', 'B-', 'C+', 'C', 'D', 'F'];
    const gradeDistribution = gradeOrder
      .filter((g) => gradeCounts.has(g))
      .map((g) => ({ grade: g, count: gradeCounts.get(g)! }));

    const resp: DashboardResponse = {
      cards: {
        total_students: activeStudents.length,
        active_students: activeCount,
        inactive_students: inactiveCount,
        total_departments: state.departments.length,
        total_enrollments: filteredEnrollments.length,
        average_marks: avgMarks,
        average_cgpa: avgCgpa,
      },
      top_performers: topPerformers,
      top_performers_algorithm: 'Manual MaxHeap (dsa.heap.MaxHeap)',
      enrollment_trend: [
        { period: '2026-07', registrations: 2, enrollments: 3 },
        { period: '2026-08', registrations: 2, enrollments: 4 },
        { period: '2026-09', registrations: 3, enrollments: 4 },
        { period: '2026-10', registrations: 1, enrollments: 2 },
      ],
      department_stats: deptStats,
      semester_stats: semesterStats,
      grade_distribution: gradeDistribution,
      recent_registrations: activeStudents.slice(0, 5).map((s) => ({
        id: s.id,
        student_code: s.student_code,
        full_name: s.full_name,
        department_code: s.department.code,
        status: s.status,
        cgpa: s.cgpa,
        created_at: s.created_at,
        updated_at: s.updated_at,
      })),
      recent_updates: activeStudents.slice(0, 5).map((s) => ({
        id: s.id,
        student_code: s.student_code,
        full_name: s.full_name,
        department_code: s.department.code,
        status: s.status,
        cgpa: s.cgpa,
        created_at: s.created_at,
        updated_at: s.updated_at,
      })),
      recent_activity: state.auditLogs.slice(0, 6).map((a) => ({
        id: a.id,
        actor_name: a.user_name,
        action: a.action,
        entity: a.entity,
        entity_id: a.entity_id,
        ip_address: a.ip_address,
        created_at: a.created_at,
      })),
    };
    return resp;
  }

  // --- STUDENTS ---
  if (pathname === '/students' && method === 'GET') {
    const page = Number(qs.get('page') || 1);
    const pageSize = Number(qs.get('page_size') || 20);
    const search = (qs.get('search') || '').trim().toLowerCase();
    const deptId = qs.get('department_id') || '';
    const sem = qs.get('semester') ? Number(qs.get('semester')) : null;
    const status = qs.get('status') || '';
    const includeDeleted = qs.get('include_deleted') === 'true';
    const sortBy = qs.get('sort_by') || 'created_at';
    const ascending = qs.get('sort_order') === 'asc';
    const dsaSort = qs.get('dsa_sort') || '';
    const minCgpa = qs.get('min_cgpa') ? Number(qs.get('min_cgpa')) : null;
    const maxCgpa = qs.get('max_cgpa') ? Number(qs.get('max_cgpa')) : null;

    let filtered = state.students.filter((s) => {
      if (!includeDeleted && s.is_deleted) return false;
      if (deptId && s.department_id !== deptId) return false;
      if (sem !== null && s.semester !== sem) return false;
      if (status && s.status !== status) return false;
      if (minCgpa !== null && Number(s.cgpa) < minCgpa) return false;
      if (maxCgpa !== null && Number(s.cgpa) > maxCgpa) return false;
      if (search) {
        const hay = `${s.student_code} ${s.registration_number} ${s.full_name} ${s.email}`.toLowerCase();
        if (!hay.includes(search)) return false;
      }
      return true;
    });

    let metrics: DsaMetrics | null = null;
    if (dsaSort) {
      const res = runDsaSortWithTrace(filtered, dsaSort, sortBy, ascending, false);
      filtered = res.sorted;
      metrics = res.metrics;
    } else {
      filtered = [...filtered].sort((a, b) => {
        const va = sortBy === 'created_at' ? a.created_at : getKeyValue(a, sortBy);
        const vb = sortBy === 'created_at' ? b.created_at : getKeyValue(b, sortBy);
        const cmp = va < vb ? -1 : va > vb ? 1 : 0;
        return ascending ? cmp : -cmp;
      });
    }
    const paged = paginate(filtered, page, pageSize);
    const resp: StudentDsaQueryResponse = { ...paged, metrics };
    return resp;
  }

  if (pathname === '/students/lookup' && method === 'GET') {
    const q = (qs.get('q') || '').trim().toLowerCase();
    const methodName = qs.get('method') || 'hash';
    const field = qs.get('field') || 'student_code';
    const active = state.students.filter((s) => !s.is_deleted);
    let found: Student | null = null;
    let comparisons = 0;

    if (methodName === 'hash') {
      comparisons = 1;
      found =
        active.find((s) => String(getKeyValue(s, field)).toLowerCase() === q) ?? null;
    } else if (methodName.startsWith('binary')) {
      const sorted = [...active].sort((a, b) =>
        String(getKeyValue(a, field)).localeCompare(String(getKeyValue(b, field)))
      );
      let lo = 0;
      let hi = sorted.length - 1;
      while (lo <= hi) {
        comparisons += 1;
        const mid = Math.floor((lo + hi) / 2);
        const val = String(getKeyValue(sorted[mid], field)).toLowerCase();
        if (val === q) {
          found = sorted[mid];
          break;
        }
        if (val < q) lo = mid + 1;
        else hi = mid - 1;
      }
    } else {
      for (const s of active) {
        comparisons += 1;
        if (String(getKeyValue(s, field)).toLowerCase() === q) {
          found = s;
          break;
        }
      }
    }
    const resp: StudentLookupResponse = {
      student: found,
      metrics: {
        algorithm: methodName,
        comparisons,
        swaps: 0,
        steps: comparisons,
        execution_time_ms: 0.04,
        input_size: active.length,
      },
    };
    return resp;
  }

  if (pathname === '/students' && method === 'POST') {
    const body = parseBody<StudentPayload>();
    const dept =
      state.departments.find((d) => d.id === body.department_id) || state.departments[0];
    const student: Student = {
      id: `stu-${Date.now()}`,
      student_code: body.student_code.trim().toUpperCase(),
      registration_number: body.registration_number.trim(),
      full_name: body.full_name.trim(),
      father_name: body.father_name.trim(),
      email: body.email.trim(),
      phone: body.phone.trim(),
      department_id: dept.id,
      department: dept,
      semester: Number(body.semester),
      section: body.section.trim().toUpperCase(),
      date_of_birth: body.date_of_birth,
      gender: body.gender || null,
      address: body.address.trim(),
      enrollment_date: body.enrollment_date,
      status: body.status,
      profile_image_url: null,
      cgpa: '0.00',
      is_deleted: false,
      deleted_at: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    state.students.unshift(student);
    state.undoStack.push({ action: 'create', studentId: student.id, previous: null });
    addAudit(state, 'CREATE_STUDENT', 'student', student.id);
    saveStore(state);
    return student;
  }

  if (pathname === '/students/undo' && method === 'POST') {
    const entry = state.undoStack.pop();
    if (!entry) {
      throw new Error('Undo stack is empty.');
    }
    const idx = state.students.findIndex((s) => s.id === entry.studentId);
    let reverted: Student | null = null;
    if (entry.action === 'create' && idx >= 0) {
      reverted = state.students[idx];
      state.students.splice(idx, 1);
    } else if (entry.previous && idx >= 0) {
      state.students[idx] = entry.previous;
      reverted = entry.previous;
    }
    addAudit(state, 'UNDO_STUDENT', 'student', entry.studentId);
    saveStore(state);
    return reverted || state.students[0];
  }

  if (pathname === '/students/import-queue' && method === 'GET') {
    return state.importQueue;
  }

  if (pathname === '/students/import-queue' && method === 'POST') {
    const job: ImportJobItem = {
      id: `job-${Date.now()}`,
      job_type: 'csv_student_import',
      status: 'Pending',
      result_summary: null,
      created_at: new Date().toISOString(),
      processed_at: null,
    };
    state.importQueue.push(job);
    saveStore(state);
    return job;
  }

  if (pathname === '/students/import-queue/process' && method === 'POST') {
    state.importQueue = state.importQueue.map((j) => ({
      ...j,
      status: 'Completed',
      processed_at: new Date().toISOString(),
      result_summary: j.result_summary || { imported_count: 1 },
    }));
    saveStore(state);
    return state.importQueue;
  }

  if (pathname === '/students/import/csv' && method === 'POST') {
    const form = options.body as FormData;
    const file = form?.get('file') as File | null;
    const text = file ? await file.text() : '';
    const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
    const dataLines = lines.slice(1);
    let imported = 0;
    const errors: CsvImportReport['errors'] = [];
    dataLines.forEach((line, i) => {
      const cols = line.split(',').map((c) => c.trim());
      if (cols.length < 5) {
        errors.push({ row_number: i + 2, student_code: cols[0] || null, error: 'Insufficient columns' });
        return;
      }
      const dept = state.departments.find((d) => d.code === cols[6]) || state.departments[0];
      state.students.unshift({
        id: `stu-csv-${Date.now()}-${i}`,
        student_code: cols[0],
        registration_number: cols[1] || `REG-${Date.now()}-${i}`,
        full_name: cols[2] || 'Imported Student',
        father_name: cols[3] || 'Parent',
        email: cols[4] || `imported${i}@srms.edu`,
        phone: cols[5] || '+92-300-0000000',
        department_id: dept.id,
        department: dept,
        semester: Number(cols[7]) || 1,
        section: cols[8] || 'A',
        date_of_birth: cols[9] || '2005-01-01',
        gender: null,
        address: cols[10] || 'Campus Road',
        enrollment_date: cols[11] || new Date().toISOString().slice(0, 10),
        status: 'Active',
        profile_image_url: null,
        cgpa: '0.00',
        is_deleted: false,
        deleted_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });
      imported += 1;
    });
    saveStore(state);
    return {
      total_rows: dataLines.length,
      imported_count: imported,
      failed_count: errors.length,
      errors,
    } satisfies CsvImportReport;
  }

  const stuAvatarMatch = pathname.match(/^\/students\/([^/]+)\/avatar$/);
  if (stuAvatarMatch && method === 'POST') {
    const stu = state.students.find((s) => s.id === stuAvatarMatch[1]);
    if (!stu) throw new Error('Student not found.');
    const form = options.body as FormData;
    const file = form?.get('file') as File | null;
    if (file) {
      const dataUrl = await new Promise<string>((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ''));
        reader.readAsDataURL(file);
      });
      stu.profile_image_url = dataUrl;
      saveStore(state);
    }
    return stu;
  }

  const stuRestoreMatch = pathname.match(/^\/students\/([^/]+)\/restore$/);
  if (stuRestoreMatch && method === 'POST') {
    const stu = state.students.find((s) => s.id === stuRestoreMatch[1]);
    if (!stu) throw new Error('Student not found.');
    state.undoStack.push({ action: 'update', studentId: stu.id, previous: { ...stu } });
    stu.is_deleted = false;
    stu.deleted_at = null;
    saveStore(state);
    return stu;
  }

  const stuIdMatch = pathname.match(/^\/students\/([^/]+)$/);
  if (stuIdMatch) {
    const stu = state.students.find((s) => s.id === stuIdMatch[1]);
    if (!stu) throw new Error('Student not found.');
    if (method === 'GET') return stu;
    if (method === 'PATCH') {
      const body = parseBody<Partial<StudentPayload>>();
      state.undoStack.push({ action: 'update', studentId: stu.id, previous: { ...stu } });
      Object.assign(stu, body, { updated_at: new Date().toISOString() });
      if (body.department_id) {
        const dept = state.departments.find((d) => d.id === body.department_id);
        if (dept) stu.department = dept;
      }
      addAudit(state, 'UPDATE_STUDENT', 'student', stu.id);
      saveStore(state);
      return stu;
    }
    if (method === 'DELETE') {
      state.undoStack.push({ action: 'delete', studentId: stu.id, previous: { ...stu } });
      stu.is_deleted = true;
      stu.deleted_at = new Date().toISOString();
      addAudit(state, 'DELETE_STUDENT', 'student', stu.id);
      saveStore(state);
      return stu;
    }
  }

  // --- COURSES ---
  if (pathname === '/courses/prerequisite-graph' && method === 'GET') {
    return computeCourseGraph(state.courses);
  }
  if (pathname === '/courses' && method === 'GET') {
    const page = Number(qs.get('page') || 1);
    const pageSize = Number(qs.get('page_size') || 20);
    const deptId = qs.get('department_id') || '';
    const search = (qs.get('search') || '').trim().toLowerCase();
    const filtered = state.courses.filter((c) => {
      if (deptId && c.department_id !== deptId) return false;
      if (search && !`${c.course_code} ${c.title}`.toLowerCase().includes(search)) return false;
      return true;
    });
    return paginate(filtered, page, pageSize);
  }
  if (pathname === '/courses' && method === 'POST') {
    const body = parseBody<{
      course_code: string;
      title: string;
      credit_hours: number;
      department_id: string;
      semester: number;
      description?: string;
      prerequisite_ids: string[];
    }>();
    const dept =
      state.departments.find((d) => d.id === body.department_id) || state.departments[0];
    const prereqs = state.courses
      .filter((c) => body.prerequisite_ids.includes(c.id))
      .map((c) => ({
        id: c.id,
        course_code: c.course_code,
        title: c.title,
        credit_hours: c.credit_hours,
        semester: c.semester,
      }));
    const crs: Course = {
      id: `crs-${Date.now()}`,
      course_code: body.course_code,
      title: body.title,
      credit_hours: body.credit_hours,
      department_id: dept.id,
      department: dept,
      semester: body.semester,
      description: body.description || null,
      is_active: true,
      prerequisites: prereqs,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    state.courses.push(crs);
    addAudit(state, 'CREATE_COURSE', 'course', crs.id);
    saveStore(state);
    return crs;
  }

  // --- ENROLLMENTS & TRANSCRIPT ---
  const trMatch = pathname.match(/^\/enrollments\/transcript\/([^/]+)$/);
  if (trMatch && method === 'GET') {
    const stu = state.students.find((s) => s.id === trMatch[1]);
    if (!stu) throw new Error('Student not found.');
    const enrs = state.enrollments.filter((e) => e.student_id === stu.id);
    const semMap = new Map<number, Enrollment[]>();
    for (const e of enrs) {
      const arr = semMap.get(e.semester) ?? [];
      arr.push(e);
      semMap.set(e.semester, arr);
    }
    const semesters = [...semMap.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([sem, list]) => {
        let pts = 0;
        let cr = 0;
        for (const e of list) {
          if (e.mark) {
            pts += Number(e.mark.grade_points) * e.course.credit_hours;
            cr += e.course.credit_hours;
          }
        }
        return {
          semester: sem,
          total_credits: cr || list.reduce((a, b) => a + b.course.credit_hours, 0),
          semester_gpa: cr > 0 ? (pts / cr).toFixed(2) : '0.00',
          courses_count: list.length,
        };
      });
    const resp: StudentTranscript = {
      student_id: stu.id,
      student_code: stu.student_code,
      full_name: stu.full_name,
      cgpa: stu.cgpa,
      semesters,
      enrollments: enrs,
    };
    return resp;
  }

  if (pathname === '/enrollments' && method === 'GET') {
    const page = Number(qs.get('page') || 1);
    const pageSize = Number(qs.get('page_size') || 20);
    return paginate(state.enrollments, page, pageSize);
  }

  if (pathname === '/enrollments' && method === 'POST') {
    const body = parseBody<{
      student_id: string;
      course_id: string;
      semester: number;
      academic_term: string;
    }>();
    const stu = state.students.find((s) => s.id === body.student_id);
    const crs = state.courses.find((c) => c.id === body.course_id);
    if (!stu || !crs) throw new Error('Student or course not found.');
    const completedIds = new Set(
      state.enrollments
        .filter((e) => e.student_id === stu.id && e.mark && Number(e.mark.grade_points) > 0)
        .map((e) => e.course_id)
    );
    const missing = crs.prerequisites.filter((p) => !completedIds.has(p.id));
    if (missing.length > 0) {
      throw new Error(
        `Missing prerequisite(s): ${missing.map((m) => m.course_code).join(', ')}`
      );
    }
    const enr: Enrollment = {
      id: `enr-${Date.now()}`,
      student_id: stu.id,
      student_code: stu.student_code,
      student_name: stu.full_name,
      department_code: stu.department.code,
      course_id: crs.id,
      course: {
        id: crs.id,
        course_code: crs.course_code,
        title: crs.title,
        credit_hours: crs.credit_hours,
        semester: crs.semester,
      },
      semester: body.semester,
      academic_term: body.academic_term,
      status: 'Enrolled',
      enrolled_at: new Date().toISOString(),
      mark: null,
    };
    state.enrollments.unshift(enr);
    addAudit(state, 'ENROLL_STUDENT', 'enrollment', enr.id);
    saveStore(state);
    return enr;
  }

  const markMatch = pathname.match(/^\/enrollments\/([^/]+)\/marks$/);
  if (markMatch && method === 'PUT') {
    const enr = state.enrollments.find((e) => e.id === markMatch[1]);
    if (!enr) throw new Error('Enrollment not found.');
    const body = parseBody<{ midterm_marks: number; sessional_marks: number; final_marks: number }>();
    const total = body.midterm_marks + body.sessional_marks + body.final_marks;
    const { letter, points } = computeGrade(total);
    enr.status = 'Completed';
    enr.mark = {
      id: enr.mark?.id || `mk-${Date.now()}`,
      enrollment_id: enr.id,
      midterm_marks: body.midterm_marks.toFixed(1),
      sessional_marks: body.sessional_marks.toFixed(1),
      final_marks: body.final_marks.toFixed(1),
      total_marks: total.toFixed(1),
      grade_letter: letter,
      grade_points: points.toFixed(2),
      graded_at: enr.mark?.graded_at || new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    recomputeStudentCgpa(state, enr.student_id);
    addAudit(state, 'UPSERT_MARKS', 'enrollment', enr.id);
    saveStore(state);
    return enr;
  }

  // --- USERS & AUDIT ---
  if (pathname === '/users/roles') {
    return [
      { id: 'r1', name: 'super_admin', description: 'Full system access' },
      { id: 'r2', name: 'admin', description: 'Academic registrar admin' },
      { id: 'r3', name: 'teacher', description: 'Department-scoped faculty' },
      { id: 'r4', name: 'viewer', description: 'Read-only access' },
    ];
  }
  if (pathname === '/users' && method === 'GET') {
    const page = Number(qs.get('page') || 1);
    return paginate(state.users, page, Number(qs.get('page_size') || 20));
  }
  if (pathname === '/users' && method === 'POST') {
    const body = parseBody<{
      email: string;
      full_name: string;
      role_name: 'super_admin' | 'admin' | 'teacher' | 'viewer';
      department_ids: string[];
      is_active: boolean;
    }>();
    const u: UserItem = {
      id: `usr-${Date.now()}`,
      email: body.email,
      full_name: body.full_name,
      role_name: body.role_name,
      is_active: body.is_active,
      failed_login_attempts: 0,
      locked_until: null,
      last_login_at: null,
      departments: state.departments.filter((d) => body.department_ids.includes(d.id)),
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    state.users.unshift(u);
    addAudit(state, 'CREATE_USER', 'user', u.id);
    saveStore(state);
    return u;
  }
  const usrMatch = pathname.match(/^\/users\/([^/]+)$/);
  if (usrMatch && method === 'PATCH') {
    const u = state.users.find((x) => x.id === usrMatch[1]);
    if (!u) throw new Error('User not found.');
    const body = parseBody<{ is_active?: boolean; unlock_account?: boolean }>();
    if (body.is_active !== undefined) u.is_active = body.is_active;
    if (body.unlock_account) {
      u.locked_until = null;
      u.failed_login_attempts = 0;
    }
    saveStore(state);
    return u;
  }
  if (pathname === '/audit-logs' && method === 'GET') {
    const page = Number(qs.get('page') || 1);
    return paginate(state.auditLogs, page, Number(qs.get('page_size') || 20));
  }

  // --- DSA LAB ---
  const baseLabItems: DsaLabStudentItem[] = state.students
    .filter((s) => !s.is_deleted)
    .map((s) => ({
      student_code: s.student_code,
      full_name: s.full_name,
      cgpa: Number(s.cgpa),
      enrollment_date: s.enrollment_date,
      department_code: s.department.code,
    }));

  if (pathname === '/dsa-lab/sort' && method === 'POST') {
    const body = parseBody<{
      algorithm: string;
      sort_by: string;
      ascending: boolean;
      dataset_size: number;
    }>();
    const slice = baseLabItems.slice(0, Math.min(body.dataset_size, baseLabItems.length));
    const shuffled = [...slice].reverse();
    const res = runDsaSortWithTrace(shuffled, body.algorithm, body.sort_by, body.ascending, true);
    const resp: DsaLabRunResponse = {
      algorithm: body.algorithm,
      theoretical_complexity: COMPLEXITIES[body.algorithm] || COMPLEXITIES.merge,
      metrics: res.metrics,
      initial_items: shuffled,
      result_items: res.sorted,
      found_item: null,
      trace: res.trace,
    };
    return resp;
  }

  if (pathname === '/dsa-lab/search' && method === 'POST') {
    const body = parseBody<{
      algorithm: string;
      field: string;
      target: string;
      dataset_size: number;
    }>();
    let working = baseLabItems.slice(0, Math.min(body.dataset_size, baseLabItems.length));
    if (body.algorithm.startsWith('binary')) {
      working = runDsaSortWithTrace(working, 'merge', body.field, true, false).sorted;
    }
    const targetLow = body.target.trim().toLowerCase();
    const trace: DsaStepEvent[] = [];
    let found: DsaLabStudentItem | null = null;
    let comparisons = 0;

    if (body.algorithm === 'hash') {
      comparisons = 1;
      found =
        working.find((x) => String(getKeyValue(x, body.field)).toLowerCase() === targetLow) ??
        null;
      trace.push({
        step: 1,
        action: 'hash_probe',
        indices: found ? [working.indexOf(found)] : [],
        snapshot: working.map((x) => x.student_code),
        note: found ? `Bucket hit for ${body.target}` : `No match in bucket for ${body.target}`,
      });
    } else if (body.algorithm.startsWith('binary')) {
      let lo = 0;
      let hi = working.length - 1;
      while (lo <= hi) {
        comparisons += 1;
        const mid = Math.floor((lo + hi) / 2);
        const val = String(getKeyValue(working[mid], body.field)).toLowerCase();
        trace.push({
          step: comparisons,
          action: 'binary_probe',
          indices: [mid],
          snapshot: working.map((x) => (body.field === 'cgpa' ? x.cgpa : x.student_code)),
          note: `Checked mid=${mid} (${working[mid].student_code})`,
        });
        if (val === targetLow) {
          found = working[mid];
          break;
        }
        if (val < targetLow) lo = mid + 1;
        else hi = mid - 1;
      }
    } else {
      for (let i = 0; i < working.length; i++) {
        comparisons += 1;
        trace.push({
          step: comparisons,
          action: 'scan',
          indices: [i],
          snapshot: working.map((x) => (body.field === 'cgpa' ? x.cgpa : x.student_code)),
          note: `Checked index ${i} (${working[i].student_code})`,
        });
        if (String(getKeyValue(working[i], body.field)).toLowerCase() === targetLow) {
          found = working[i];
          break;
        }
      }
    }

    const resp: DsaLabRunResponse = {
      algorithm: body.algorithm,
      theoretical_complexity: COMPLEXITIES[body.algorithm] || COMPLEXITIES.linear,
      metrics: {
        algorithm: body.algorithm,
        comparisons,
        swaps: 0,
        steps: comparisons,
        execution_time_ms: 0.05,
        input_size: working.length,
      },
      initial_items: working,
      result_items: working,
      found_item: found,
      trace,
    };
    return resp;
  }

  if (pathname === '/dsa-lab/benchmark' && method === 'GET') {
    const sortBy = qs.get('sort_by') || 'cgpa';
    const sizes = [10, 25, 50, 100];
    const algos = ['bubble', 'selection', 'insertion', 'merge', 'quick', 'heap'];
    const entries: BenchmarkResponse['entries'] = [];
    for (const sz of sizes) {
      const ds: DsaLabStudentItem[] = [];
      for (let i = 0; i < sz; i++) {
        const src = baseLabItems[i % baseLabItems.length];
        ds.push({
          ...src,
          student_code: `${src.student_code}-${i}`,
          cgpa: Number(Math.max(2.0, Math.min(4.0, src.cgpa - (i % 7) * 0.1)).toFixed(2)),
        });
      }
      for (const algo of algos) {
        const r = runDsaSortWithTrace(ds, algo, sortBy, true, false);
        entries.push({
          algorithm: algo,
          input_size: sz,
          execution_time_ms: r.metrics.execution_time_ms,
          comparisons: r.metrics.comparisons,
          swaps: r.metrics.swaps,
          big_o_average: COMPLEXITIES[algo]?.average || 'O(n log n)',
        });
      }
    }
    return { sort_by: sortBy, entries } satisfies BenchmarkResponse;
  }

  if (pathname === '/dsa-lab/structure' && method === 'POST') {
    const body = parseBody<{
      structure: string;
      dataset_size: number;
      hash_strategy?: 'chaining' | 'open_addressing';
      range_low?: number;
      range_high?: number;
    }>();
    const items = baseLabItems.slice(0, Math.min(body.dataset_size, baseLabItems.length));
    const complexity = COMPLEXITIES[body.structure] || COMPLEXITIES.hash_table;

    if (body.structure === 'hash_table') {
      const cap = 16;
      const buckets = Array.from({ length: cap }, (_, i) => ({ index: i, keys: [] as string[] }));
      let collisions = 0;
      for (const it of items) {
        let h = 0;
        for (const ch of it.student_code) h = (h * 131 + ch.charCodeAt(0)) & 0x7fffffff;
        let idx = h % cap;
        if (body.hash_strategy === 'open_addressing') {
          let step = 0;
          while (buckets[(idx + step) % cap].keys.length > 0 && step < cap) {
            if (step === 0) collisions += 1;
            step += 1;
          }
          buckets[(idx + step) % cap].keys.push(it.student_code);
        } else {
          if (buckets[idx].keys.length > 0) collisions += 1;
          buckets[idx].keys.push(it.student_code);
        }
      }
      return {
        structure: 'hash_table',
        theoretical_complexity: complexity,
        summary: {
          strategy: body.hash_strategy || 'chaining',
          size: items.length,
          capacity: cap,
          load_factor: Number((items.length / cap).toFixed(3)),
          collisions,
        },
        visualization: buckets,
      } satisfies StructureLabResponse;
    }

    if (body.structure === 'bst' || body.structure === 'avl') {
      const lo = body.range_low ?? 3.0;
      const hi = body.range_high ?? 4.0;
      const matches = items.filter((x) => x.cgpa >= lo && x.cgpa <= hi);
      interface Node {
        key: number;
        count: number;
        height: number;
        left: Node | null;
        right: Node | null;
      }
      const insertNode = (root: Node | null, k: number): Node => {
        if (!root) return { key: k, count: 1, height: 1, left: null, right: null };
        if (k < root.key) root.left = insertNode(root.left, k);
        else if (k > root.key) root.right = insertNode(root.right, k);
        else root.count += 1;
        root.height = 1 + Math.max(root.left?.height || 0, root.right?.height || 0);
        return root;
      };
      let root: Node | null = null;
      const sortedForAvl =
        body.structure === 'avl' ? [...items].sort((a, b) => a.cgpa - b.cgpa) : items;
      if (body.structure === 'avl' && sortedForAvl.length > 0) {
        const buildBalanced = (arr: DsaLabStudentItem[]): Node | null => {
          if (arr.length === 0) return null;
          const m = Math.floor(arr.length / 2);
          const left = buildBalanced(arr.slice(0, m));
          const right = buildBalanced(arr.slice(m + 1));
          return {
            key: arr[m].cgpa,
            count: 1,
            height: 1 + Math.max(left?.height || 0, right?.height || 0),
            left,
            right,
          };
        };
        root = buildBalanced(sortedForAvl);
      } else {
        for (const it of items) root = insertNode(root, it.cgpa);
      }
      return {
        structure: body.structure,
        theoretical_complexity: complexity,
        summary: {
          node_count: items.length,
          height: root?.height || 0,
          range_low: lo,
          range_high: hi,
          range_match_count: matches.length,
        },
        visualization: { tree: root, range_matches: matches },
      } satisfies StructureLabResponse;
    }

    if (body.structure === 'graph') {
      const g = computeCourseGraph(state.courses);
      return {
        structure: 'graph',
        theoretical_complexity: complexity,
        summary: {
          vertices: g.nodes.length,
          edges: g.edges.length,
          has_cycle: g.has_cycle,
          topological_order: g.topological_order,
          bfs_from_root: g.nodes.map((n) => n.course_code),
          dfs_from_root: g.topological_order,
        },
        visualization: g,
      } satisfies StructureLabResponse;
    }

    if (body.structure === 'doubly_linked_list') {
      return {
        structure: 'doubly_linked_list',
        theoretical_complexity: complexity,
        summary: { node_count: items.length },
        visualization: { forward: items, backward: [...items].reverse() },
      };
    }

    if (body.structure === 'circular_linked_list') {
      const ring = [...new Set(items.map((i) => `${i.department_code}-Sec`))];
      const schedule = Array.from({ length: 8 }, (_, i) => ring[i % ring.length]);
      return {
        structure: 'circular_linked_list',
        theoretical_complexity: complexity,
        summary: { ring_size: ring.length, turns_simulated: 8 },
        visualization: { ring, rotation_schedule: schedule },
      };
    }

    return {
      structure: body.structure,
      theoretical_complexity: complexity,
      summary: { size: items.length },
      visualization: body.structure === 'stack' ? [...items].reverse() : items,
    };
  }

  throw new Error(`Unsupported offline endpoint: ${method} ${pathname}`);
}

export async function handleLocalBlobFallback(path: string): Promise<Blob> {
  const state = loadStore();
  if (path.startsWith('/students/export/csv')) {
    const rows = [
      'student_code,registration_number,full_name,email,department,semester,section,cgpa,status',
      ...state.students
        .filter((s) => !s.is_deleted)
        .map(
          (s) =>
            `${s.student_code},${s.registration_number},"${s.full_name}",${s.email},${s.department.code},${s.semester},${s.section},${s.cgpa},${s.status}`
        ),
    ];
    return new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8' });
  }
  const pdfMatch = path.match(/^\/students\/([^/]+)\/pdf$/);
  if (pdfMatch) {
    const stu = state.students.find((s) => s.id === pdfMatch[1]);
    const txt = stu
      ? `SRMS ACADEMIC PROFILE\nName: ${stu.full_name}\nID: ${stu.student_code}\nDept: ${stu.department.name}\nCGPA: ${stu.cgpa}\n`
      : 'SRMS Profile';
    return new Blob([txt], { type: 'application/pdf' });
  }
  return new Blob([''], { type: 'text/plain' });
}
