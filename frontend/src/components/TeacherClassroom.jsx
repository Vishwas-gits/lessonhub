import React, { useCallback, useEffect, useState } from 'react';
import {
  BookOpen,
  KeyRound,
  Plus,
  RefreshCw,
  Trash2,
  UserPlus,
  Users
} from 'lucide-react';
import {
  addStudentToClass,
  assignPackToClass,
  createTeacherClass,
  fetchTeacherClasses,
  fetchTeacherPacks,
  removePackFromClass,
  removeStudentFromClass,
  rotateTeacherClassJoinCode
} from '../api';

export default function TeacherClassroom() {
  const [classes, setClasses] = useState([]);
  const [packs, setPacks] = useState([]);
  const [className, setClassName] = useState('');
  const [studentIdentifiers, setStudentIdentifiers] = useState({});
  const [selectedPacks, setSelectedPacks] = useState({});
  const [joinCodes, setJoinCodes] = useState({});
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const refresh = useCallback(async () => {
    const [classData, packData] = await Promise.all([
      fetchTeacherClasses(),
      fetchTeacherPacks()
    ]);
    setClasses(classData);
    setPacks(packData);
  }, []);

  useEffect(() => {
    let active = true;
    const loadClassroomData = async () => {
      try {
        const [classData, packData] = await Promise.all([
          fetchTeacherClasses(),
          fetchTeacherPacks()
        ]);
        if (active) {
          setClasses(classData);
          setPacks(packData);
        }
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadClassroomData();
    return () => {
      active = false;
    };
  }, [refresh]);

  const runAction = async (action, successMessage, onSuccess) => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await action();
      if (onSuccess) onSuccess(result);
      await refresh();
      setNotice(successMessage);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCreateClass = (event) => {
    event.preventDefault();
    const name = className.trim();
    if (!name) return;
    runAction(
      () => createTeacherClass(name),
      'Class created. Share its join code with students.',
      (created) => {
        setClassName('');
        setJoinCodes((current) => ({ ...current, [created.id]: created.join_code }));
      }
    );
  };

  const handleAddStudent = (event, classroom) => {
    event.preventDefault();
    const identifier = (studentIdentifiers[classroom.id] || '').trim();
    if (!identifier) return;
    runAction(
      () => addStudentToClass(classroom.id, identifier),
      'Student added to the class.',
      () => setStudentIdentifiers((current) => ({ ...current, [classroom.id]: '' }))
    );
  };

  const handleRotateJoinCode = (classroom) => {
    runAction(
      () => rotateTeacherClassJoinCode(classroom.id),
      'Join code rotated. The previous code no longer works.',
      (result) => setJoinCodes((current) => ({
        ...current,
        [classroom.id]: result.join_code
      }))
    );
  };

  const handleAssignPack = (classroom) => {
    const packId = selectedPacks[classroom.id];
    if (!packId) return;
    runAction(
      () => assignPackToClass(classroom.id, packId),
      'Learning pack assigned to the class.'
    );
  };

  if (loading) {
    return <div className="flex-1 py-16 text-center text-sm text-[#64748B]">Loading class management...</div>;
  }

  return (
    <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8 space-y-6">
      <section className="premium-card p-6">
        <div className="flex items-center gap-3 mb-2">
          <div className="p-2 rounded-xl bg-[#123C35] text-[#D4AF37]">
            <Users className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-[#123C35]">Class Management</h1>
            <p className="text-xs text-[#64748B]">Enroll students and share teacher-approved learning packs.</p>
          </div>
        </div>
        <form onSubmit={handleCreateClass} className="mt-5 flex flex-col sm:flex-row gap-2">
          <input
            value={className}
            onChange={(event) => setClassName(event.target.value)}
            maxLength={120}
            placeholder="Class name, e.g. Biology 8A"
            aria-label="New class name"
            className="flex-1 px-3 py-2 rounded-xl border border-[#CBD5E1] text-sm focus:outline-none focus:ring-2 focus:ring-[#123C35]/30"
          />
          <button
            type="submit"
            disabled={busy || !className.trim()}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-[#123C35] text-white text-sm font-semibold disabled:opacity-50"
          >
            <Plus className="w-4 h-4" /> Create class
          </button>
        </form>
      </section>

      {(error || notice) && (
        <div
          role={error ? 'alert' : 'status'}
          className={`p-3 rounded-xl text-sm ${error ? 'bg-rose-50 text-rose-800 border border-rose-200' : 'bg-emerald-50 text-emerald-800 border border-emerald-200'}`}
        >
          {error || notice}
        </div>
      )}

      {classes.length === 0 ? (
        <div className="premium-card p-8 text-center text-sm text-[#64748B]">
          No classes yet. Create a class to enroll students and assign packs.
        </div>
      ) : (
        <div className="space-y-5">
          {classes.map((classroom) => {
            const assignedIds = new Set(classroom.assigned_packs.map((pack) => pack.pack_id));
            const availablePacks = packs.filter((pack) => !assignedIds.has(pack.id));
            const joinCode = joinCodes[classroom.id];
            return (
              <section key={classroom.id} className="premium-card p-5 sm:p-6 space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-[#123C35]">{classroom.name}</h2>
                    <p className="text-xs text-[#64748B] mt-1">
                      {classroom.student_count} enrolled student{classroom.student_count === 1 ? '' : 's'}
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleRotateJoinCode(classroom)}
                    className="inline-flex items-center justify-center gap-2 px-3 py-2 rounded-xl border border-[#CBD5E1] text-xs font-semibold text-[#123C35] hover:bg-slate-50 disabled:opacity-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5" /> Generate join code
                  </button>
                </div>

                {joinCode && (
                  <div className="flex flex-wrap items-center gap-2 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-950">
                    <KeyRound className="w-4 h-4" />
                    <span className="text-xs font-semibold">Student join code:</span>
                    <code className="px-2 py-1 rounded bg-white border border-amber-200 font-mono text-sm select-all">
                      {joinCode}
                    </code>
                    <span className="text-[11px]">Visible only until you leave this page or rotate it.</span>
                  </div>
                )}

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  <div className="space-y-3">
                    <h3 className="text-sm font-bold text-[#123C35] flex items-center gap-2">
                      <Users className="w-4 h-4" /> Students
                    </h3>
                    <form onSubmit={(event) => handleAddStudent(event, classroom)} className="flex gap-2">
                      <input
                        value={studentIdentifiers[classroom.id] || ''}
                        onChange={(event) => setStudentIdentifiers((current) => ({
                          ...current,
                          [classroom.id]: event.target.value
                        }))}
                        placeholder="Student email or ID"
                        aria-label={`Add student to ${classroom.name}`}
                        className="min-w-0 flex-1 px-3 py-2 rounded-xl border border-[#CBD5E1] text-xs"
                      />
                      <button
                        type="submit"
                        disabled={busy || !(studentIdentifiers[classroom.id] || '').trim()}
                        className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-[#123C35] text-white text-xs font-semibold disabled:opacity-50"
                      >
                        <UserPlus className="w-3.5 h-3.5" /> Add
                      </button>
                    </form>
                    {classroom.students.length === 0 ? (
                      <p className="text-xs text-[#64748B]">No students enrolled yet.</p>
                    ) : (
                      <ul className="divide-y divide-slate-100">
                        {classroom.students.map((student) => (
                          <li key={student.id} className="py-2 flex items-center justify-between gap-2">
                            <div className="min-w-0">
                              <p className="text-xs font-semibold text-[#1F2937] truncate">{student.name}</p>
                              <p className="text-[11px] text-[#64748B] truncate">
                                {student.email}{student.student_id ? ` · ${student.student_id}` : ''}
                              </p>
                            </div>
                            <button
                              type="button"
                              disabled={busy}
                              aria-label={`Remove ${student.name}`}
                              onClick={() => runAction(
                                () => removeStudentFromClass(classroom.id, student.id),
                                'Student removed from the class.'
                              )}
                              className="p-2 rounded-lg text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <div className="space-y-3">
                    <h3 className="text-sm font-bold text-[#123C35] flex items-center gap-2">
                      <BookOpen className="w-4 h-4" /> Assigned learning packs
                    </h3>
                    {availablePacks.length > 0 && (
                      <div className="flex gap-2">
                        <select
                          value={selectedPacks[classroom.id] || ''}
                          onChange={(event) => setSelectedPacks((current) => ({
                            ...current,
                            [classroom.id]: event.target.value
                          }))}
                          aria-label={`Select pack for ${classroom.name}`}
                          className="min-w-0 flex-1 px-3 py-2 rounded-xl border border-[#CBD5E1] text-xs bg-white"
                        >
                          <option value="">Choose a pack</option>
                          {availablePacks.map((pack) => (
                            <option key={pack.id} value={pack.id}>{pack.contract_title}</option>
                          ))}
                        </select>
                        <button
                          type="button"
                          disabled={busy || !selectedPacks[classroom.id]}
                          onClick={() => handleAssignPack(classroom)}
                          className="px-3 py-2 rounded-xl bg-[#123C35] text-white text-xs font-semibold disabled:opacity-50"
                        >
                          Assign
                        </button>
                      </div>
                    )}
                    {classroom.assigned_packs.length === 0 ? (
                      <p className="text-xs text-[#64748B]">No packs assigned to this class yet.</p>
                    ) : (
                      <ul className="divide-y divide-slate-100">
                        {classroom.assigned_packs.map((pack) => (
                          <li key={pack.pack_id} className="py-2 flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-[#1F2937]">{pack.title}</span>
                            <button
                              type="button"
                              disabled={busy}
                              aria-label={`Remove ${pack.title} from ${classroom.name}`}
                              onClick={() => runAction(
                                () => removePackFromClass(classroom.id, pack.pack_id),
                                'Learning pack removed from the class.'
                              )}
                              className="p-2 rounded-lg text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              </section>
            );
          })}
        </div>
      )}
    </main>
  );
}
