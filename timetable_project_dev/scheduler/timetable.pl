% ============================================================================
% SWI-Prolog CLP(FD) University Timetable Scheduler
% Інтегровано з Django (timetable_project_dev/scheduler/solver.py)
%
% Модель обмежень (Constraint Satisfaction Problem):
%   - Кожне заняття має змінну часового слоту SlotVar in (1..7 \/ 9..40):
%       Day    = (Slot - 1) // 8 + 1   (1=Пн .. 5=Пт)
%       Period = (Slot - 1) mod 8 + 1  (Пн: 1..7, Вт..Пт: 1..8; слот 8 виключено)
%   - Кожне заняття має змінну аудиторії RoomVar in RoomIds.
%   - Жорсткі обмеження:
%       1. Недоступність викладача (конкретна пара або весь день).
%       2. Один викладач не може вести дві пари одночасно (all_distinct).
%       3. Одна академічна група не може бути на двох парах одночасно,
%          включно з потоковими (груповими) лекціями (all_distinct).
%       4. Один студент (у т.ч. через вибіркові компоненти ВК) не може мати
%          перетин між парами своєї групи та обраними вибірковими (all_distinct).
%       5. Одна аудиторія не може бути зайнята двома парами в один слот:
%          (Slot1 #= Slot2) #==> (Room1 #\= Room2).
%       6. Усунення симетрії для кількох пар однієї вимоги: Slot1 #< Slot2.
% ============================================================================

:- use_module(library(clpfd)).
:- use_module(library(http/json)).
:- use_module(library(time)).
:- use_module(library(lists)).

% Точка входу з командного рядка (викликається з Python / Django):
% swipl -q -f timetable.pl -g "run_cli('input.json', 'output.json'), halt."
run_cli(InputPath, OutputPath) :-
    catch(
        solve_json_files(InputPath, OutputPath),
        Error,
        (
            format(string(ErrMsg), 'Помилка виконання Prolog: ~w', [Error]),
            write_json_file(OutputPath, _{
                status: "error",
                engine: "swi-prolog-clpfd",
                reason: ErrMsg,
                elapsed_ms: 0,
                assignments: []
            })
        )
    ).

solve_json_files(InputPath, OutputPath) :-
    open(InputPath, read, InStream, [encoding(utf8)]),
    json_read_dict(InStream, InputDict),
    close(InStream),

    Rooms   = InputDict.get(rooms, []),
    Tasks   = InputDict.get(tasks, []),
    Timeout = InputDict.get(timeout_seconds, 10),

    get_time(T0),
    (   Rooms == []
    ->  ResultDict = _{
            status: "unsat",
            engine: "swi-prolog-clpfd",
            reason: "Не передано жодної аудиторії для розподілу.",
            elapsed_ms: 0,
            assignments: []
        }
    ;   Tasks == []
    ->  ResultDict = _{
            status: "ok",
            engine: "swi-prolog-clpfd",
            reason: "",
            elapsed_ms: 0,
            assignments: []
        }
    ;   solve_tasks_with_timeout(Tasks, Rooms, Timeout, T0, ResultDict)
    ),
    write_json_file(OutputPath, ResultDict).

write_json_file(OutputPath, Dict) :-
    open(OutputPath, write, OutStream, [encoding(utf8)]),
    json_write_dict(OutStream, Dict, [width(0)]),
    close(OutStream).

% Побудова моделі CLP(FD) та запуск пошуку з обмеженням часу
solve_tasks_with_timeout(TaskDicts, Rooms, Timeout, T0, ResultDict) :-
    list_to_fd_domain(Rooms, RoomDomain),
    build_vars(TaskDicts, RoomDomain, TaskVars, SlotVars, RoomVars),
    (   apply_all_constraints(TaskVars)
    ->  append(SlotVars, RoomVars, AllVars),
        catch(
            call_with_time_limit(Timeout, labeling([ff], AllVars)),
            time_limit_exceeded,
            TimedOut = true
        ),
        get_time(T1),
        ElapsedMs is round((T1 - T0) * 1000),
        (   TimedOut == true
        ->  format(string(Msg), 'SWI-Prolog CLP(FD): перевищено ліміт часу (~w с).', [Timeout]),
            ResultDict = _{
                status: "timeout",
                engine: "swi-prolog-clpfd",
                reason: Msg,
                elapsed_ms: ElapsedMs,
                assignments: []
            }
        ;   ground(AllVars)
        ->  build_assignments(TaskVars, Assignments),
            ResultDict = _{
                status: "ok",
                engine: "swi-prolog-clpfd",
                reason: "",
                elapsed_ms: ElapsedMs,
                assignments: Assignments
            }
        ;   ResultDict = _{
                status: "unsat",
                engine: "swi-prolog-clpfd",
                reason: "SWI-Prolog CLP(FD): неможливо розставити всі пари без колізій за заданими обмеженнями.",
                elapsed_ms: ElapsedMs,
                assignments: []
            }
        )
    ;   get_time(T1),
        ElapsedMs is round((T1 - T0) * 1000),
        ResultDict = _{
            status: "unsat",
            engine: "swi-prolog-clpfd",
            reason: "SWI-Prolog CLP(FD): суперечливі початкові обмеження (наприклад, перевантажений викладач або група).",
            elapsed_ms: ElapsedMs,
            assignments: []
        }
    ).

% Перетворення списку ID аудиторій у скінченний домен CLP(FD)
list_to_fd_domain([R], R) :- !.
list_to_fd_domain([R | Rs], R \/ Dom) :-
    list_to_fd_domain(Rs, Dom).

% Створення CLP(FD) змінних для кожного заняття:
% tv(TaskId, ReqId, TeacherId, SubjectId, IsStream, GroupKeys, StudentIds, SlotVar, RoomVar)
build_vars([], _, [], [], []).
build_vars([Dict | Rest], RoomDomain,
           [tv(TaskId, ReqId, TeacherId, SubjectId, IsStream, GroupKeys, StudentIds, SlotVar, RoomVar) | RestVars],
           [SlotVar | RestSlots],
           [RoomVar | RestRooms]) :-
    TaskId         = Dict.task_id,
    ReqId          = Dict.req_id,
    TeacherId      = Dict.teacher_id,
    SubjectId      = Dict.subject_id,
    IsStream       = Dict.is_stream,
    GroupKeys      = Dict.group_keys,
    StudentIds     = Dict.student_ids,
    ForbiddenSlots = Dict.forbidden_slots,

    % Домен часових слотів: Пн 1..7 (слоти 1..7), Вт..Пт 1..8 (слоти 9..40)
    SlotVar in 1..7 \/ 9..40,
    apply_forbidden_slots(ForbiddenSlots, SlotVar),

    % Домен аудиторій
    RoomVar in RoomDomain,

    build_vars(Rest, RoomDomain, RestVars, RestSlots, RestRooms).

apply_forbidden_slots([], _).
apply_forbidden_slots([Forbidden | Rest], SlotVar) :-
    SlotVar #\= Forbidden,
    apply_forbidden_slots(Rest, SlotVar).

% Накладання всіх глобальних та попарних обмежень CLP(FD)
apply_all_constraints(TaskVars) :-
    % 1. Глобальний пропагатор all_distinct по кожному викладачу
    collect_teacher_pairs(TaskVars, TeacherPairs),
    apply_grouped_all_distinct(TeacherPairs),

    % 2. Глобальний пропагатор all_distinct по кожній академічній групі (включаючи потоки)
    collect_group_pairs(TaskVars, GroupPairs),
    apply_grouped_all_distinct(GroupPairs),

    % 3. Глобальний пропагатор all_distinct по кожному студенту (ОК + вибіркові ВК)
    collect_student_pairs(TaskVars, StudentPairs),
    apply_grouped_all_distinct(StudentPairs),

    % 4. Попарні обмеження на аудиторії та усунення симетрії
    apply_pairwise_constraints(TaskVars).

collect_teacher_pairs([], []).
collect_teacher_pairs([tv(_, _, TeacherId, _, _, _, _, SlotVar, _) | Rest], [TeacherId-SlotVar | Pairs]) :-
    collect_teacher_pairs(Rest, Pairs).

collect_group_pairs([], []).
collect_group_pairs([tv(_, _, _, _, _, GroupKeys, _, SlotVar, _) | Rest], Pairs) :-
    pair_keys_with_slot(GroupKeys, SlotVar, LocalPairs),
    collect_group_pairs(Rest, RestPairs),
    append(LocalPairs, RestPairs, Pairs).

collect_student_pairs([], []).
collect_student_pairs([tv(_, _, _, _, _, _, StudentIds, SlotVar, _) | Rest], Pairs) :-
    pair_keys_with_slot(StudentIds, SlotVar, LocalPairs),
    collect_student_pairs(Rest, RestPairs),
    append(LocalPairs, RestPairs, Pairs).

pair_keys_with_slot([], _, []).
pair_keys_with_slot([K | Ks], SlotVar, [K-SlotVar | Rest]) :-
    pair_keys_with_slot(Ks, SlotVar, Rest).

apply_grouped_all_distinct(Pairs) :-
    keysort(Pairs, Sorted),
    group_pairs_by_key(Sorted, Grouped),
    constrain_all_distinct_groups(Grouped).

constrain_all_distinct_groups([]).
constrain_all_distinct_groups([_Key-SlotList | Rest]) :-
    (   SlotList = [_, _ | _]
    ->  all_distinct(SlotList)
    ;   true
    ),
    constrain_all_distinct_groups(Rest).

% Попарні обмеження між будь-якими двома заняттями:
%   - якщо однакова вимога навантаження (Req1 =:= Req2) -> Slot1 #< Slot2 (symmetry breaking)
%   - якщо слоти збігаються -> аудиторії мають бути різні: (Slot1 #= Slot2) #==> (Room1 #\= Room2)
apply_pairwise_constraints([]).
apply_pairwise_constraints([T | Rest]) :-
    constrain_against_rest(T, Rest),
    apply_pairwise_constraints(Rest).

constrain_against_rest(_, []).
constrain_against_rest(
    tv(Id1, Req1, T1, Sub1, Str1, G1, St1, Slot1, Room1),
    [tv(Id2, Req2, T2, _Sub2, _Str2, G2, St2, Slot2, Room2) | Rest]
) :-
    % Якщо дві пари з однієї вимоги, впорядковуємо слоти для прискорення пошуку
    (   Req1 =:= Req2, Id1 < Id2
    ->  Slot1 #< Slot2
    ;   true
    ),
    % Якщо є спільний викладач, спільна група або спільний студент — слоти гарантовано різні;
    % інакше слоти можуть збігатися, але тоді аудиторії мають бути різні!
    (   (T1 =:= T2 ; lists_intersect(G1, G2) ; lists_intersect(St1, St2))
    ->  Slot1 #\= Slot2
    ;   (Slot1 #= Slot2) #==> (Room1 #\= Room2)
    ),
    constrain_against_rest(tv(Id1, Req1, T1, Sub1, Str1, G1, St1, Slot1, Room1), Rest).

lists_intersect([H | _], List2) :-
    memberchk(H, List2), !.
lists_intersect([_ | T], List2) :-
    lists_intersect(T, List2).

% Декодування знайдених слотів назад у Day (1..5) та Period (1..8)
build_assignments([], []).
build_assignments([tv(TaskId, ReqId, TeacherId, SubjectId, IsStream, _, _, Slot, RoomId) | Rest],
                  [_{
                      task_id: TaskId,
                      req_id: ReqId,
                      teacher_id: TeacherId,
                      subject_id: SubjectId,
                      is_stream: IsStream,
                      day: Day,
                      period: Period,
                      room_id: RoomId
                  } | OutRest]) :-
    Day is (Slot - 1) // 8 + 1,
    Period is (Slot - 1) mod 8 + 1,
    build_assignments(Rest, OutRest).
