import React, { useEffect, useState } from 'react';
import { ApiError } from '../../api/client';
import { studentsApi } from '../../api/students';
import { useToast } from '../../context/ToastContext';
import type { Department } from '../../types/api';
import type { Student, StudentPayload, StudentStatus } from '../../types/student';
import { Modal } from './Modal';

interface StudentFormModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  departments: Department[];
  initialStudent?: Student | null;
}

const EMPTY_FORM: StudentPayload = {
  student_code: '',
  registration_number: '',
  full_name: '',
  father_name: '',
  email: '',
  phone: '',
  department_id: '',
  semester: 1,
  section: 'A',
  date_of_birth: '2005-01-01',
  gender: '',
  address: '',
  enrollment_date: new Date().toISOString().slice(0, 10),
  status: 'Active',
};

export const StudentFormModal: React.FC<StudentFormModalProps> = ({
  open,
  onClose,
  onSaved,
  departments,
  initialStudent,
}) => {
  const { showToast } = useToast();
  const [form, setForm] = useState<StudentPayload>(EMPTY_FORM);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    setFieldErrors({});
    setFormError(null);
    if (initialStudent) {
      setForm({
        student_code: initialStudent.student_code,
        registration_number: initialStudent.registration_number,
        full_name: initialStudent.full_name,
        father_name: initialStudent.father_name,
        email: initialStudent.email,
        phone: initialStudent.phone,
        department_id: initialStudent.department_id,
        semester: initialStudent.semester,
        section: initialStudent.section,
        date_of_birth: initialStudent.date_of_birth,
        gender: initialStudent.gender || '',
        address: initialStudent.address,
        enrollment_date: initialStudent.enrollment_date,
        status: initialStudent.status,
      });
    } else {
      setForm({
        ...EMPTY_FORM,
        department_id: departments[0]?.id || '',
      });
    }
  }, [open, initialStudent, departments]);

  const validate = (): boolean => {
    const errs: Record<string, string> = {};
    if (form.student_code.trim().length < 3) errs.student_code = 'Student ID must be at least 3 characters.';
    if (form.registration_number.trim().length < 3)
      errs.registration_number = 'Registration number is required.';
    if (form.full_name.trim().length < 2) errs.full_name = 'Full name is required.';
    if (form.father_name.trim().length < 2) errs.father_name = 'Father name is required.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) errs.email = 'Enter a valid email address.';
    if (!/^\+?[0-9\-\s]{7,20}$/.test(form.phone.trim()))
      errs.phone = 'Enter a valid phone number (7-20 digits).';
    if (!form.department_id) errs.department_id = 'Department is required.';
    if (form.address.trim().length < 3) errs.address = 'Address is required.';
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (!validate()) return;

    setSaving(true);
    try {
      const payload: StudentPayload = {
        ...form,
        gender: form.gender?.trim() ? form.gender.trim() : null,
      };
      if (initialStudent) {
        await studentsApi.update(initialStudent.id, payload);
        showToast('Student record updated.', 'success');
      } else {
        await studentsApi.create(payload);
        showToast('Student record added.', 'success');
      }
      onSaved();
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setFormError(err.message);
      } else {
        setFormError('Unable to save student record.');
      }
    } finally {
      setSaving(false);
    }
  };

  const renderInput = (
    id: Extract<keyof StudentPayload, string>,
    label: string,
    type = 'text',
    placeholder = ''
  ) => (
    <div>
      <label htmlFor={`stu-${id}`} className="block text-xs font-medium text-slate-700 dark:text-slate-300">
        {label}
      </label>
      <input
        id={`stu-${id}`}
        type={type}
        value={String(form[id] ?? '')}
        placeholder={placeholder}
        onChange={(e) => setForm((prev) => ({ ...prev, [id]: e.target.value }))}
        className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
      />
      {fieldErrors[id] && <p className="mt-1 text-xs text-red-600">{fieldErrors[id]}</p>}
    </div>
  );

  return (
    <Modal
      open={open}
      title={initialStudent ? `Edit Student · ${initialStudent.student_code}` : 'Add New Student'}
      onClose={onClose}
      maxWidthClass="max-w-3xl"
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4" noValidate>
        {formError && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800 dark:border-red-900/60 dark:bg-red-950/60 dark:text-red-200"
          >
            {formError}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {renderInput('student_code', 'Student ID *', 'text', 'STD-2026-0031')}
          {renderInput('registration_number', 'Registration Number *', 'text', '2026-CS-031')}
          {renderInput('full_name', 'Full Name *')}
          {renderInput('father_name', 'Father Name *')}
          {renderInput('email', 'Email *', 'email', 'student@srms.edu')}
          {renderInput('phone', 'Phone *', 'tel', '+92-300-1234567')}

          <div>
            <label htmlFor="stu-dept" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Department *
            </label>
            <select
              id="stu-dept"
              value={form.department_id}
              onChange={(e) => setForm((prev) => ({ ...prev, department_id: e.target.value }))}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.code} - {d.name}
                </option>
              ))}
            </select>
            {fieldErrors.department_id && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.department_id}</p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="stu-sem" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
                Semester *
              </label>
              <select
                id="stu-sem"
                value={form.semester}
                onChange={(e) => setForm((prev) => ({ ...prev, semester: Number(e.target.value) }))}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
              >
                {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
                  <option key={s} value={s}>
                    Semester {s}
                  </option>
                ))}
              </select>
            </div>
            {renderInput('section', 'Section *', 'text', 'A')}
          </div>

          {renderInput('date_of_birth', 'Date of Birth *', 'date')}
          {renderInput('enrollment_date', 'Enrollment Date *', 'date')}

          <div>
            <label htmlFor="stu-gender" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Gender (Optional)
            </label>
            <select
              id="stu-gender"
              value={form.gender || ''}
              onChange={(e) => setForm((prev) => ({ ...prev, gender: e.target.value }))}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="">Prefer not to say</option>
              <option value="Male">Male</option>
              <option value="Female">Female</option>
              <option value="Other">Other</option>
            </select>
          </div>

          <div>
            <label htmlFor="stu-status" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
              Status *
            </label>
            <select
              id="stu-status"
              value={form.status}
              onChange={(e) => setForm((prev) => ({ ...prev, status: e.target.value as StudentStatus }))}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
              <option value="Graduated">Graduated</option>
              <option value="Suspended">Suspended</option>
            </select>
          </div>
        </div>

        <div>
          <label htmlFor="stu-address" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
            Address *
          </label>
          <textarea
            id="stu-address"
            rows={2}
            value={form.address}
            onChange={(e) => setForm((prev) => ({ ...prev, address: e.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
          />
          {fieldErrors.address && <p className="mt-1 text-xs text-red-600">{fieldErrors.address}</p>}
        </div>

        <div className="flex items-center justify-end gap-3 border-t border-slate-200 pt-4 dark:border-slate-800">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-[#0F2547] px-5 py-2 text-sm font-semibold text-white hover:bg-[#163361] disabled:opacity-60"
          >
            {saving ? 'Saving...' : initialStudent ? 'Save Changes' : 'Add Student'}
          </button>
        </div>
      </form>
    </Modal>
  );
};
