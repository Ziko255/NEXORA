/* ============================================================
   NEXORA i18n — Internationalization Engine
   Supports: FR (default) · EN · AR (RTL) · ES
   Usage:
     window.t('nav.dashboard')          → translated string
     window.i18n.setLanguage('ar')      → switch language
     data-i18n="KEY"                    → auto-translate textContent
     data-i18n-text="KEY"               → update last text node (icons safe)
     data-i18n-placeholder="KEY"        → auto-translate placeholder
   ============================================================ */
(function () {

  /* ── Translations bundle ─────────────────────────────────── */
  const T = {
    fr: {
      nav: {
        dashboard: 'Tableau de bord', students: 'Étudiants',
        attendance: 'Présences', scan: 'Reconnaissance',
        subjects: 'Matières', schedule: 'Emploi du temps',
        sessions: 'Sessions', logout: 'Déconnexion', profile: 'Mon Profil',
        prof_students: 'Mes Étudiants', prof_attendance: 'Présences',
        prof_schedule: 'Emploi du temps',
        student_subjects: 'Mes Matières', student_schedule: 'Emploi du temps',
        student_profile: 'Mon profil',
        section_navigation: 'Navigation', section_academic: 'Académique',
        section_myspace: 'Mon espace',
      },
      status: {
        present: 'Présent', absent: 'Absent', late: 'En retard',
        justified: 'Justifié', not_scanned: 'Non scanné',
      },
      session_status: {
        active: 'En cours', upcoming: 'À venir',
        ended: 'Terminée', closed: 'Fermée', scheduled: 'Planifiée',
      },
      common: {
        loading: 'Chargement...', no_data: 'Aucune donnée',
        save: 'Enregistrer', cancel: 'Annuler', confirm: 'Confirmer',
        close: 'Fermer', edit: 'Modifier', delete: 'Supprimer',
        add: 'Ajouter', search: 'Rechercher', refresh: 'Actualiser',
        see_all: 'Voir tout', back: 'Retour', see_details: 'Voir les détails',
        all_classes: 'Toutes les classes', all_statuses: 'Tous les statuts',
        student_count: 'étudiant(s)', session_count: 'session(s)',
        see_list: 'Voir la liste',
      },
      dashboard: {
        title: 'Tableau de bord',
        total_students: 'Étudiants total', present_today: "Présents aujourd'hui",
        absent_today: "Absents aujourd'hui", classes: 'Classes',
        active_sessions: 'Sessions actives', late_today: "En retard aujourd'hui",
        global_rate: 'Taux global', today_sessions: 'Sessions du jour',
        recent_scans: 'Derniers scans', class_stats: 'Statistiques par classe',
        top_absent: 'Étudiants les plus absents',
        no_sessions_today: "Aucune session aujourd'hui",
        no_scans: 'Aucun scan', no_classes: 'Aucune classe',
        no_absences: 'Aucune absence !',
        col_class: 'Classe', col_subject: 'Matière',
        col_schedule: 'Horaire', col_student: 'Étudiant',
        col_time: 'Heure', col_absences: 'Absences',
      },
      attendance: {
        title: 'Présences — Sessions du jour',
        sessions_today: "Sessions aujourd'hui", in_progress: 'En cours',
        present_total: 'Présents (total)', absent_total: 'Absents (total)',
        reset: 'Réinitialiser',
        search_placeholder: 'Rechercher matière, classe, prof...',
        present: 'Présents', late: 'Retards', absent: 'Absents',
        not_scanned: 'Non scannés', rate: 'Taux',
        no_sessions: "Aucune session aujourd'hui",
        create_session: 'Créer une session',
        loading_sessions: 'Chargement des sessions...',
        reset_title: 'Réinitialiser les présences',
        reset_confirm_msg: 'Cette action va supprimer définitivement toutes les données de présence et les justifications.',
        reset_irreversible: 'Cette opération est irréversible.',
        reset_btn: 'Confirmer la réinitialisation',
        all_statuses: 'Tous les statuts',
      },
      session_details: {
        title: 'Feuille de présence',
        total_students: 'Total étudiants', present: 'Présents',
        late: 'En retard', absent: 'Absents',
        attendance_rate: 'Taux de présence',
        full_sheet: 'Feuille de présence complète',
        search_student: 'Rechercher un étudiant...',
        not_assigned: 'Non assigné', loading: 'Chargement...',
        no_student: 'Aucun étudiant trouvé',
        col_student: 'Étudiant', col_status: 'Statut',
        col_scan_time: 'Heure de scan',
        filter_present: 'Présent', filter_late: 'En retard',
        filter_absent: 'Absent', filter_not_scanned: 'Non scanné',
      },
      students: {
        title: 'Étudiants', page_title: 'Gestion des Étudiants', add_btn: 'Ajouter',
        search_placeholder: 'Rechercher...', search_by_name: 'Rechercher par nom ou email...',
        col_name: 'Nom', col_email: 'Email', col_student: 'Étudiant',
        col_class: 'Classe', col_category: 'Catégorie', col_actions: 'Actions',
        stat_total: 'Total étudiants', stat_dai: 'Étudiants DAI',
        stat_pme: 'Étudiants PME', stat_face: 'Avec visage enregistré',
        all_cats: 'Tous', none_found: 'Aucun étudiant trouvé', added_ok: 'Étudiant ajouté avec succès.',
        modal_add: 'Ajouter un étudiant', modal_face: 'Enregistrer le visage',
        lbl_firstname: 'Prénom', lbl_lastname: 'Nom', lbl_password: 'Mot de passe',
        lbl_category: 'Catégorie', lbl_class: 'Classe', lbl_photo: 'Photo du visage',
        choose: '— Choisir —', choose_class: '— Choisir une classe —',
        btn_register_face: 'Enregistrer le visage', btn_update: 'Mettre à jour',
        face_registered: 'Visage enregistré', no_face: 'Aucun visage enregistré',
        rate_label: 'Taux de présence', recent_att: 'Dernières présences',
      },
      admin_sessions: {
        title: 'Gestion des Sessions',
        generate_btn: 'Générer', add_btn: 'Session manuelle',
        col_class: 'Classe', col_subject: 'Matière',
        col_date: 'Date', col_time: 'Horaire', col_prof: 'Professeur',
        col_status: 'Statut', col_actions: 'Actions',
        all_classes: 'Toutes les classes', all_statuses: 'Tous les statuts',
        no_sessions: 'Aucune session trouvée',
      },
      prof: {
        my_students: 'Mes étudiants', present_today: "Présents aujourd'hui",
        absent_today: "Absents aujourd'hui", total_att: 'Total présences',
        weekly_chart: 'Présences — 7 derniers jours',
        recent_att: 'Dernières présences', today_sessions: "Sessions d'aujourd'hui",
        at_risk: 'Étudiants à risque', see_list: 'Voir la liste',
        no_attendance: 'Aucune présence', no_sessions: "Aucune session aujourd'hui.",
        in_progress: 'En cours', done: 'Terminée', scheduled: 'Planifiée',
        title_att: 'Mes Sessions & Présences',
        kpi_total: 'Total sessions', kpi_active: 'En cours',
        kpi_avg_rate: 'Taux moyen', kpi_total_absent: 'Total absences',
        no_sessions_found: 'Aucune session trouvée',
        search_sessions: 'Rechercher session, classe...',
        all_statuses: 'Tous les statuts', date_from: 'Du', date_to: 'Au',
        live_session: 'Session en cours', no_live: 'Aucune session active en ce moment',
        col_student: 'Étudiant', col_status: 'Statut', col_scan_time: 'Heure de scan',
        search_student: 'Rechercher un étudiant...',
        at_risk_label: 'À risque', at_risk_threshold: '≥ 20% absences',
        good_att: 'Bonne assiduité', to_watch: 'À surveiller', stat_total: 'Total',
        sort_name_asc: 'Nom A→Z', sort_name_desc: 'Nom Z→A',
        sort_rate_best: 'Taux ↓ (meilleur)', sort_rate_risk: 'Taux ↑ (à risque)',
        no_class_dept: 'Aucune classe trouvée', no_student: 'Aucun étudiant trouvé',
      },
      student: {
        total_scans: 'Total scans', present: 'Présences',
        absent: 'Absences', late: 'Retards',
        today_status: "Statut aujourd'hui", my_dept: 'Ma filière',
        history: 'Mon historique de présences',
        not_registered: 'Non enregistré', waiting_scan: 'En attente de scan',
        scanned_at: 'Scanné à', session_ended: 'Session terminée',
        present_today: "Présent(e) aujourd'hui",
        late_today: "En retard aujourd'hui",
        absent_today: "Absent(e) aujourd'hui",
        no_records: 'Aucune présence enregistrée', entries: 'entrée(s)',
        col_date: 'Date', col_subject: 'Matière',
        col_time: 'Heure', col_status: 'Statut',
      },
      table: {
        student: 'Étudiant', class: 'Classe', subject: 'Matière',
        schedule: 'Horaire', status: 'Statut', time: 'Heure',
        date: 'Date', rate: 'Taux', absences: 'Absences',
        professor: 'Professeur', name: 'Nom', email: 'Email',
        actions: 'Actions', rank: '#',
      },
    },

    en: {
      nav: {
        dashboard: 'Dashboard', students: 'Students',
        attendance: 'Attendance', scan: 'Face Scan',
        subjects: 'Subjects', schedule: 'Schedule',
        sessions: 'Sessions', logout: 'Logout', profile: 'My Profile',
        prof_students: 'My Students', prof_attendance: 'Attendance',
        prof_schedule: 'Schedule',
        student_subjects: 'My Subjects', student_schedule: 'Schedule',
        student_profile: 'My Profile',
        section_navigation: 'Navigation', section_academic: 'Academic',
        section_myspace: 'My Space',
      },
      status: {
        present: 'Present', absent: 'Absent', late: 'Late',
        justified: 'Justified', not_scanned: 'Not scanned',
      },
      session_status: {
        active: 'Active', upcoming: 'Upcoming',
        ended: 'Ended', closed: 'Closed', scheduled: 'Scheduled',
      },
      common: {
        loading: 'Loading...', no_data: 'No data',
        save: 'Save', cancel: 'Cancel', confirm: 'Confirm',
        close: 'Close', edit: 'Edit', delete: 'Delete',
        add: 'Add', search: 'Search', refresh: 'Refresh',
        see_all: 'See all', back: 'Back', see_details: 'View details',
        all_classes: 'All classes', all_statuses: 'All statuses',
        student_count: 'student(s)', session_count: 'session(s)',
        see_list: 'See list',
      },
      dashboard: {
        title: 'Dashboard',
        total_students: 'Total Students', present_today: 'Present Today',
        absent_today: 'Absent Today', classes: 'Classes',
        active_sessions: 'Active Sessions', late_today: 'Late Today',
        global_rate: 'Global Rate', today_sessions: "Today's Sessions",
        recent_scans: 'Recent Scans', class_stats: 'Class Statistics',
        top_absent: 'Most Absent Students',
        no_sessions_today: 'No sessions today',
        no_scans: 'No scans', no_classes: 'No classes',
        no_absences: 'No absences!',
        col_class: 'Class', col_subject: 'Subject',
        col_schedule: 'Schedule', col_student: 'Student',
        col_time: 'Time', col_absences: 'Absences',
      },
      attendance: {
        title: "Attendance — Today's Sessions",
        sessions_today: 'Sessions Today', in_progress: 'In Progress',
        present_total: 'Present (total)', absent_total: 'Absent (total)',
        reset: 'Reset',
        search_placeholder: 'Search subject, class, professor...',
        present: 'Present', late: 'Late', absent: 'Absent',
        not_scanned: 'Not Scanned', rate: 'Rate',
        no_sessions: 'No sessions today',
        create_session: 'Create session',
        loading_sessions: 'Loading sessions...',
        reset_title: 'Reset Attendance',
        reset_confirm_msg: 'This action will permanently delete all attendance data and justifications.',
        reset_irreversible: 'This operation is irreversible.',
        reset_btn: 'Confirm Reset',
        all_statuses: 'All statuses',
      },
      session_details: {
        title: 'Attendance Sheet',
        total_students: 'Total Students', present: 'Present',
        late: 'Late', absent: 'Absent',
        attendance_rate: 'Attendance Rate',
        full_sheet: 'Full Attendance Sheet',
        search_student: 'Search a student...',
        not_assigned: 'Not assigned', loading: 'Loading...',
        no_student: 'No student found',
        col_student: 'Student', col_status: 'Status',
        col_scan_time: 'Scan Time',
        filter_present: 'Present', filter_late: 'Late',
        filter_absent: 'Absent', filter_not_scanned: 'Not scanned',
      },
      students: {
        title: 'Students', page_title: 'Student Management', add_btn: 'Add',
        search_placeholder: 'Search...', search_by_name: 'Search by name or email...',
        col_name: 'Name', col_email: 'Email', col_student: 'Student',
        col_class: 'Class', col_category: 'Category', col_actions: 'Actions',
        stat_total: 'Total students', stat_dai: 'DAI Students',
        stat_pme: 'PME Students', stat_face: 'With registered face',
        all_cats: 'All', none_found: 'No student found', added_ok: 'Student added successfully.',
        modal_add: 'Add a student', modal_face: 'Register face',
        lbl_firstname: 'First name', lbl_lastname: 'Last name', lbl_password: 'Password',
        lbl_category: 'Category', lbl_class: 'Class', lbl_photo: 'Face photo',
        choose: '— Choose —', choose_class: '— Choose a class —',
        btn_register_face: 'Register face', btn_update: 'Update',
        face_registered: 'Face registered', no_face: 'No face registered',
        rate_label: 'Attendance rate', recent_att: 'Recent attendance',
      },
      admin_sessions: {
        title: 'Session Management',
        generate_btn: 'Generate', add_btn: 'Manual Session',
        col_class: 'Class', col_subject: 'Subject',
        col_date: 'Date', col_time: 'Schedule', col_prof: 'Professor',
        col_status: 'Status', col_actions: 'Actions',
        all_classes: 'All classes', all_statuses: 'All statuses',
        no_sessions: 'No sessions found',
      },
      prof: {
        my_students: 'My Students', present_today: 'Present Today',
        absent_today: 'Absent Today', total_att: 'Total Attendance',
        weekly_chart: 'Attendance — Last 7 Days',
        recent_att: 'Recent Attendance', today_sessions: "Today's Sessions",
        at_risk: 'At-Risk Students', see_list: 'See list',
        no_attendance: 'No attendance', no_sessions: 'No sessions today.',
        in_progress: 'Active', done: 'Ended', scheduled: 'Scheduled',
        title_att: 'My Sessions & Attendance',
        kpi_total: 'Total sessions', kpi_active: 'Active',
        kpi_avg_rate: 'Avg rate', kpi_total_absent: 'Total absences',
        no_sessions_found: 'No sessions found',
        search_sessions: 'Search session, class...',
        all_statuses: 'All statuses', date_from: 'From', date_to: 'To',
        live_session: 'Active session', no_live: 'No active session right now',
        col_student: 'Student', col_status: 'Status', col_scan_time: 'Scan Time',
        search_student: 'Search a student...',
        at_risk_label: 'At risk', at_risk_threshold: '≥ 20% absences',
        good_att: 'Good attendance', to_watch: 'To watch', stat_total: 'Total',
        sort_name_asc: 'Name A→Z', sort_name_desc: 'Name Z→A',
        sort_rate_best: 'Rate ↓ (best)', sort_rate_risk: 'Rate ↑ (at risk)',
        no_class_dept: 'No class found', no_student: 'No student found',
      },
      student: {
        total_scans: 'Total Scans', present: 'Attendance',
        absent: 'Absences', late: 'Late',
        today_status: "Today's Status", my_dept: 'My Program',
        history: 'My Attendance History',
        not_registered: 'Not registered', waiting_scan: 'Awaiting scan',
        scanned_at: 'Scanned at', session_ended: 'Session ended',
        present_today: 'Present today',
        late_today: 'Late today', absent_today: 'Absent today',
        no_records: 'No attendance records', entries: 'record(s)',
        col_date: 'Date', col_subject: 'Subject',
        col_time: 'Time', col_status: 'Status',
      },
      table: {
        student: 'Student', class: 'Class', subject: 'Subject',
        schedule: 'Schedule', status: 'Status', time: 'Time',
        date: 'Date', rate: 'Rate', absences: 'Absences',
        professor: 'Professor', name: 'Name', email: 'Email',
        actions: 'Actions', rank: '#',
      },
    },

    ar: {
      nav: {
        dashboard: 'لوحة التحكم', students: 'الطلاب',
        attendance: 'الحضور', scan: 'المسح الضوئي',
        subjects: 'المواد', schedule: 'الجدول الزمني',
        sessions: 'الجلسات', logout: 'تسجيل الخروج', profile: 'ملفي الشخصي',
        prof_students: 'طلابي', prof_attendance: 'الحضور',
        prof_schedule: 'الجدول الزمني',
        student_subjects: 'موادي', student_schedule: 'الجدول الزمني',
        student_profile: 'ملفي',
        section_navigation: 'التنقل', section_academic: 'الأكاديمي',
        section_myspace: 'فضائي',
      },
      status: {
        present: 'حاضر', absent: 'غائب', late: 'متأخر',
        justified: 'مبرر', not_scanned: 'لم يُسجَّل',
      },
      session_status: {
        active: 'جارية', upcoming: 'قادمة',
        ended: 'منتهية', closed: 'مغلقة', scheduled: 'مجدولة',
      },
      common: {
        loading: 'جاري التحميل...', no_data: 'لا توجد بيانات',
        save: 'حفظ', cancel: 'إلغاء', confirm: 'تأكيد',
        close: 'إغلاق', edit: 'تعديل', delete: 'حذف',
        add: 'إضافة', search: 'بحث', refresh: 'تحديث',
        see_all: 'عرض الكل', back: 'رجوع', see_details: 'عرض التفاصيل',
        all_classes: 'جميع الفصول', all_statuses: 'جميع الحالات',
        student_count: 'طالب/طلاب', session_count: 'جلسة/جلسات',
        see_list: 'عرض القائمة',
      },
      dashboard: {
        title: 'لوحة التحكم',
        total_students: 'إجمالي الطلاب', present_today: 'الحضور اليوم',
        absent_today: 'الغائبون اليوم', classes: 'الفصول',
        active_sessions: 'الجلسات النشطة', late_today: 'المتأخرون اليوم',
        global_rate: 'المعدل العام', today_sessions: 'جلسات اليوم',
        recent_scans: 'آخر عمليات المسح', class_stats: 'إحصائيات الفصول',
        top_absent: 'أكثر الطلاب غياباً',
        no_sessions_today: 'لا توجد جلسات اليوم',
        no_scans: 'لا توجد عمليات مسح', no_classes: 'لا توجد فصول',
        no_absences: 'لا غيابات!',
        col_class: 'الفصل', col_subject: 'المادة',
        col_schedule: 'الجدول', col_student: 'الطالب',
        col_time: 'الوقت', col_absences: 'الغيابات',
      },
      attendance: {
        title: 'الحضور — جلسات اليوم',
        sessions_today: 'الجلسات اليوم', in_progress: 'جارية',
        present_total: 'الحاضرون (المجموع)', absent_total: 'الغائبون (المجموع)',
        reset: 'إعادة تعيين',
        search_placeholder: 'ابحث عن مادة، فصل، أستاذ...',
        present: 'حاضرون', late: 'متأخرون', absent: 'غائبون',
        not_scanned: 'غير مسجلين', rate: 'المعدل',
        no_sessions: 'لا توجد جلسات اليوم',
        create_session: 'إنشاء جلسة',
        loading_sessions: 'جاري تحميل الجلسات...',
        reset_title: 'إعادة تعيين الحضور',
        reset_confirm_msg: 'سيؤدي هذا الإجراء إلى حذف جميع بيانات الحضور والمبررات نهائياً.',
        reset_irreversible: 'هذه العملية لا يمكن التراجع عنها.',
        reset_btn: 'تأكيد إعادة التعيين',
        all_statuses: 'جميع الحالات',
      },
      session_details: {
        title: 'كشف الحضور',
        total_students: 'إجمالي الطلاب', present: 'حاضرون',
        late: 'متأخرون', absent: 'غائبون',
        attendance_rate: 'معدل الحضور',
        full_sheet: 'كشف الحضور الكامل',
        search_student: 'ابحث عن طالب...',
        not_assigned: 'غير محدد', loading: 'جاري التحميل...',
        no_student: 'لا يوجد طالب',
        col_student: 'الطالب', col_status: 'الحالة',
        col_scan_time: 'وقت المسح',
        filter_present: 'حاضر', filter_late: 'متأخر',
        filter_absent: 'غائب', filter_not_scanned: 'لم يُسجَّل',
      },
      students: {
        title: 'الطلاب', page_title: 'إدارة الطلاب', add_btn: 'إضافة',
        search_placeholder: 'بحث...', search_by_name: 'ابحث بالاسم أو البريد...',
        col_name: 'الاسم', col_email: 'البريد الإلكتروني', col_student: 'الطالب',
        col_class: 'الفصل', col_category: 'الفئة', col_actions: 'الإجراءات',
        stat_total: 'إجمالي الطلاب', stat_dai: 'طلاب DAI',
        stat_pme: 'طلاب PME', stat_face: 'بوجه مسجل',
        all_cats: 'الكل', none_found: 'لا يوجد طالب', added_ok: 'تمت إضافة الطالب بنجاح.',
        modal_add: 'إضافة طالب', modal_face: 'تسجيل الوجه',
        lbl_firstname: 'الاسم الأول', lbl_lastname: 'الاسم الأخير', lbl_password: 'كلمة المرور',
        lbl_category: 'الفئة', lbl_class: 'الفصل', lbl_photo: 'صورة الوجه',
        choose: '— اختر —', choose_class: '— اختر فصلاً —',
        btn_register_face: 'تسجيل الوجه', btn_update: 'تحديث',
        face_registered: 'الوجه مسجل', no_face: 'لا يوجد وجه مسجل',
        rate_label: 'نسبة الحضور', recent_att: 'آخر الحضور',
      },
      admin_sessions: {
        title: 'إدارة الجلسات',
        generate_btn: 'توليد', add_btn: 'جلسة يدوية',
        col_class: 'الفصل', col_subject: 'المادة',
        col_date: 'التاريخ', col_time: 'الجدول', col_prof: 'الأستاذ',
        col_status: 'الحالة', col_actions: 'الإجراءات',
        all_classes: 'جميع الفصول', all_statuses: 'جميع الحالات',
        no_sessions: 'لا توجد جلسات',
      },
      prof: {
        my_students: 'طلابي', present_today: 'الحضور اليوم',
        absent_today: 'الغائبون اليوم', total_att: 'إجمالي الحضور',
        weekly_chart: 'الحضور — آخر 7 أيام',
        recent_att: 'آخر حضور', today_sessions: 'جلسات اليوم',
        at_risk: 'الطلاب في خطر', see_list: 'عرض القائمة',
        no_attendance: 'لا يوجد حضور', no_sessions: 'لا توجد جلسات اليوم.',
        in_progress: 'جارية', done: 'منتهية', scheduled: 'مجدولة',
        title_att: 'جلساتي والحضور',
        kpi_total: 'إجمالي الجلسات', kpi_active: 'جارية',
        kpi_avg_rate: 'متوسط المعدل', kpi_total_absent: 'إجمالي الغيابات',
        no_sessions_found: 'لا توجد جلسات',
        search_sessions: 'ابحث عن جلسة، فصل...',
        all_statuses: 'جميع الحالات', date_from: 'من', date_to: 'إلى',
        live_session: 'جلسة جارية', no_live: 'لا توجد جلسة نشطة الآن',
        col_student: 'الطالب', col_status: 'الحالة', col_scan_time: 'وقت المسح',
        search_student: 'ابحث عن طالب...',
        at_risk_label: 'في خطر', at_risk_threshold: '≥ 20% غيابات',
        good_att: 'حضور جيد', to_watch: 'تحت المراقبة', stat_total: 'المجموع',
        sort_name_asc: 'الاسم أ→ي', sort_name_desc: 'الاسم ي→أ',
        sort_rate_best: 'المعدل ↓ (الأفضل)', sort_rate_risk: 'المعدل ↑ (خطر)',
        no_class_dept: 'لا توجد فصول', no_student: 'لا يوجد طالب',
      },
      student: {
        total_scans: 'إجمالي المسح', present: 'الحضور',
        absent: 'الغياب', late: 'التأخير',
        today_status: 'حالة اليوم', my_dept: 'تخصصي',
        history: 'سجل حضوري',
        not_registered: 'غير مسجل', waiting_scan: 'في انتظار المسح',
        scanned_at: 'تم المسح في', session_ended: 'انتهت الجلسة',
        present_today: 'حاضر/ة اليوم',
        late_today: 'متأخر/ة اليوم', absent_today: 'غائب/ة اليوم',
        no_records: 'لا توجد سجلات حضور', entries: 'إدخال/إدخالات',
        col_date: 'التاريخ', col_subject: 'المادة',
        col_time: 'الوقت', col_status: 'الحالة',
      },
      table: {
        student: 'الطالب', class: 'الفصل', subject: 'المادة',
        schedule: 'الجدول', status: 'الحالة', time: 'الوقت',
        date: 'التاريخ', rate: 'المعدل', absences: 'الغيابات',
        professor: 'الأستاذ', name: 'الاسم', email: 'البريد الإلكتروني',
        actions: 'الإجراءات', rank: '#',
      },
    },

    es: {
      nav: {
        dashboard: 'Panel de control', students: 'Estudiantes',
        attendance: 'Asistencia', scan: 'Reconocimiento',
        subjects: 'Materias', schedule: 'Horario',
        sessions: 'Sesiones', logout: 'Cerrar sesión', profile: 'Mi Perfil',
        prof_students: 'Mis Estudiantes', prof_attendance: 'Asistencia',
        prof_schedule: 'Horario',
        student_subjects: 'Mis Materias', student_schedule: 'Horario',
        student_profile: 'Mi Perfil',
        section_navigation: 'Navegación', section_academic: 'Académico',
        section_myspace: 'Mi espacio',
      },
      status: {
        present: 'Presente', absent: 'Ausente', late: 'Tardanza',
        justified: 'Justificado', not_scanned: 'No escaneado',
      },
      session_status: {
        active: 'En curso', upcoming: 'Próxima',
        ended: 'Terminada', closed: 'Cerrada', scheduled: 'Programada',
      },
      common: {
        loading: 'Cargando...', no_data: 'Sin datos',
        save: 'Guardar', cancel: 'Cancelar', confirm: 'Confirmar',
        close: 'Cerrar', edit: 'Editar', delete: 'Eliminar',
        add: 'Agregar', search: 'Buscar', refresh: 'Actualizar',
        see_all: 'Ver todo', back: 'Volver', see_details: 'Ver detalles',
        all_classes: 'Todas las clases', all_statuses: 'Todos los estados',
        student_count: 'estudiante(s)', session_count: 'sesión/sesiones',
        see_list: 'Ver lista',
      },
      dashboard: {
        title: 'Panel de control',
        total_students: 'Total Estudiantes', present_today: 'Presentes hoy',
        absent_today: 'Ausentes hoy', classes: 'Clases',
        active_sessions: 'Sesiones activas', late_today: 'Tardanzas hoy',
        global_rate: 'Tasa global', today_sessions: 'Sesiones de hoy',
        recent_scans: 'Escaneos recientes', class_stats: 'Estadísticas por clase',
        top_absent: 'Estudiantes más ausentes',
        no_sessions_today: 'Sin sesiones hoy',
        no_scans: 'Sin escaneos', no_classes: 'Sin clases',
        no_absences: '¡Sin ausencias!',
        col_class: 'Clase', col_subject: 'Materia',
        col_schedule: 'Horario', col_student: 'Estudiante',
        col_time: 'Hora', col_absences: 'Ausencias',
      },
      attendance: {
        title: 'Asistencia — Sesiones de hoy',
        sessions_today: 'Sesiones hoy', in_progress: 'En progreso',
        present_total: 'Presentes (total)', absent_total: 'Ausentes (total)',
        reset: 'Restablecer',
        search_placeholder: 'Buscar materia, clase, profesor...',
        present: 'Presentes', late: 'Tardanzas', absent: 'Ausentes',
        not_scanned: 'No escaneados', rate: 'Tasa',
        no_sessions: 'Sin sesiones hoy',
        create_session: 'Crear sesión',
        loading_sessions: 'Cargando sesiones...',
        reset_title: 'Restablecer asistencia',
        reset_confirm_msg: 'Esta acción eliminará permanentemente todos los datos de asistencia y justificaciones.',
        reset_irreversible: 'Esta operación es irreversible.',
        reset_btn: 'Confirmar restablecimiento',
        all_statuses: 'Todos los estados',
      },
      session_details: {
        title: 'Hoja de asistencia',
        total_students: 'Total estudiantes', present: 'Presentes',
        late: 'Tardanzas', absent: 'Ausentes',
        attendance_rate: 'Tasa de asistencia',
        full_sheet: 'Hoja de asistencia completa',
        search_student: 'Buscar un estudiante...',
        not_assigned: 'No asignado', loading: 'Cargando...',
        no_student: 'Ningún estudiante encontrado',
        col_student: 'Estudiante', col_status: 'Estado',
        col_scan_time: 'Hora de escaneo',
        filter_present: 'Presente', filter_late: 'Tardanza',
        filter_absent: 'Ausente', filter_not_scanned: 'No escaneado',
      },
      students: {
        title: 'Estudiantes', page_title: 'Gestión de Estudiantes', add_btn: 'Añadir',
        search_placeholder: 'Buscar...', search_by_name: 'Buscar por nombre o email...',
        col_name: 'Nombre', col_email: 'Email', col_student: 'Estudiante',
        col_class: 'Clase', col_category: 'Categoría', col_actions: 'Acciones',
        stat_total: 'Total estudiantes', stat_dai: 'Estudiantes DAI',
        stat_pme: 'Estudiantes PME', stat_face: 'Con cara registrada',
        all_cats: 'Todos', none_found: 'Ningún estudiante', added_ok: 'Estudiante añadido.',
        modal_add: 'Añadir estudiante', modal_face: 'Registrar cara',
        lbl_firstname: 'Nombre', lbl_lastname: 'Apellido', lbl_password: 'Contraseña',
        lbl_category: 'Categoría', lbl_class: 'Clase', lbl_photo: 'Foto del rostro',
        choose: '— Elegir —', choose_class: '— Elegir una clase —',
        btn_register_face: 'Registrar cara', btn_update: 'Actualizar',
        face_registered: 'Cara registrada', no_face: 'Sin cara registrada',
        rate_label: 'Tasa de asistencia', recent_att: 'Últimas asistencias',
      },
      admin_sessions: {
        title: 'Gestión de Sesiones',
        generate_btn: 'Generar', add_btn: 'Sesión manual',
        col_class: 'Clase', col_subject: 'Materia',
        col_date: 'Fecha', col_time: 'Horario', col_prof: 'Profesor',
        col_status: 'Estado', col_actions: 'Acciones',
        all_classes: 'Todas las clases', all_statuses: 'Todos los estados',
        no_sessions: 'Sin sesiones',
      },
      prof: {
        my_students: 'Mis estudiantes', present_today: 'Presentes hoy',
        absent_today: 'Ausentes hoy', total_att: 'Total asistencia',
        weekly_chart: 'Asistencia — Últimos 7 días',
        recent_att: 'Asistencia reciente', today_sessions: 'Sesiones de hoy',
        at_risk: 'Estudiantes en riesgo', see_list: 'Ver lista',
        no_attendance: 'Sin asistencia', no_sessions: 'Sin sesiones hoy.',
        in_progress: 'En curso', done: 'Terminada', scheduled: 'Programada',
        title_att: 'Mis Sesiones y Asistencia',
        kpi_total: 'Total sesiones', kpi_active: 'En curso',
        kpi_avg_rate: 'Tasa promedio', kpi_total_absent: 'Total ausencias',
        no_sessions_found: 'Sin sesiones',
        search_sessions: 'Buscar sesión, clase...',
        all_statuses: 'Todos los estados', date_from: 'Desde', date_to: 'Hasta',
        live_session: 'Sesión activa', no_live: 'Sin sesión activa ahora',
        col_student: 'Estudiante', col_status: 'Estado', col_scan_time: 'Hora de escaneo',
        search_student: 'Buscar un estudiante...',
        at_risk_label: 'En riesgo', at_risk_threshold: '≥ 20% ausencias',
        good_att: 'Buena asistencia', to_watch: 'A vigilar', stat_total: 'Total',
        sort_name_asc: 'Nombre A→Z', sort_name_desc: 'Nombre Z→A',
        sort_rate_best: 'Tasa ↓ (mejor)', sort_rate_risk: 'Tasa ↑ (riesgo)',
        no_class_dept: 'Sin clases', no_student: 'Ningún estudiante',
      },
      student: {
        total_scans: 'Total escaneos', present: 'Asistencia',
        absent: 'Ausencias', late: 'Tardanzas',
        today_status: 'Estado hoy', my_dept: 'Mi programa',
        history: 'Mi historial de asistencia',
        not_registered: 'No registrado', waiting_scan: 'Esperando escaneo',
        scanned_at: 'Escaneado a', session_ended: 'Sesión terminada',
        present_today: 'Presente hoy',
        late_today: 'Tardanza hoy', absent_today: 'Ausente hoy',
        no_records: 'Sin registros de asistencia', entries: 'registro(s)',
        col_date: 'Fecha', col_subject: 'Materia',
        col_time: 'Hora', col_status: 'Estado',
      },
      table: {
        student: 'Estudiante', class: 'Clase', subject: 'Materia',
        schedule: 'Horario', status: 'Estado', time: 'Hora',
        date: 'Fecha', rate: 'Tasa', absences: 'Ausencias',
        professor: 'Profesor', name: 'Nombre', email: 'Email',
        actions: 'Acciones', rank: '#',
      },
    },
  };

  /* ── Nav href → translation key ─────────────────────────── */
  const NAV_HREF = {
    'dashboard.html':           'nav.dashboard',
    'students.html':            'nav.students',
    'attendance.html':          'nav.attendance',
    'scan.html':                'nav.scan',
    'admin-subjects.html':      'nav.subjects',
    'admin-schedule.html':      'nav.schedule',
    'admin-sessions.html':      'nav.sessions',
    'professor-dashboard.html': 'nav.dashboard',
    'professor-students.html':  'nav.prof_students',
    'professor-attendance.html':'nav.prof_attendance',
    'professor-schedule.html':  'nav.prof_schedule',
    'professor-profile.html':   'nav.profile',
    'student-dashboard.html':   'nav.dashboard',
    'student-subjects.html':    'nav.student_subjects',
    'student-schedule.html':    'nav.student_schedule',
    'student-profile.html':     'nav.student_profile',
  };

  /* ── State ───────────────────────────────────────────────── */
  let lang = localStorage.getItem('nexora_lang') || 'fr';

  /* ── Core translation function ───────────────────────────── */
  function t(key, fallback) {
    const parts = key.split('.');
    let val = T[lang] || T.fr;
    for (const p of parts) {
      if (val == null) { val = undefined; break; }
      val = val[p];
    }
    if (val != null && val !== undefined) return val;
    // fallback to FR
    val = T.fr;
    for (const p of parts) {
      if (val == null) { val = undefined; break; }
      val = val[p];
    }
    return val ?? fallback ?? key;
  }

  /* ── Apply translations to DOM ───────────────────────────── */
  function applyTranslations() {
    // data-i18n: update textContent
    document.querySelectorAll('[data-i18n]').forEach(el => {
      el.textContent = t(el.dataset.i18n);
    });
    // data-i18n-text: update last TEXT_NODE (keeps icons intact)
    document.querySelectorAll('[data-i18n-text]').forEach(el => {
      let node = null;
      for (const n of el.childNodes) {
        if (n.nodeType === Node.TEXT_NODE) node = n;
      }
      if (node) node.textContent = ' ' + t(el.dataset.i18nText);
    });
    // data-i18n-placeholder
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
      el.placeholder = t(el.dataset.i18nPlaceholder);
    });
    // data-i18n on <option>
    document.querySelectorAll('option[data-i18n]').forEach(el => {
      el.textContent = t(el.dataset.i18n);
    });

    // Auto-translate sidebar nav links via href
    document.querySelectorAll('.sidebar-nav .nav-link').forEach(link => {
      const href = link.getAttribute('href');
      if (!link.dataset.i18nKey) {
        const k = NAV_HREF[href];
        if (!k) return;
        link.dataset.i18nKey = k;
      }
      let textNode = null;
      for (const n of link.childNodes) {
        if (n.nodeType === Node.TEXT_NODE && n.textContent.trim()) textNode = n;
      }
      if (textNode) textNode.textContent = ' ' + t(link.dataset.i18nKey);
    });

    // Auto-translate nav section labels (.nav-label)
    document.querySelectorAll('.nav-label').forEach(el => {
      if (!el.dataset.i18nKey) {
        const map = {
          'Navigation': 'nav.section_navigation',
          'Académique':  'nav.section_academic',
          'Mon espace':  'nav.section_myspace',
        };
        const k = map[el.textContent.trim()];
        if (!k) return;
        el.dataset.i18nKey = k;
      }
      el.textContent = t(el.dataset.i18nKey);
    });

    // Auto-translate logout / sidebar-footer nav-link
    document.querySelectorAll('.sidebar-footer .nav-link').forEach(btn => {
      let textNode = null;
      for (const n of btn.childNodes) {
        if (n.nodeType === Node.TEXT_NODE && n.textContent.trim()) textNode = n;
      }
      if (textNode) textNode.textContent = ' ' + t('nav.logout');
    });

    // Update lang-selector button active state
    document.querySelectorAll('.i18n-btn').forEach(btn => {
      const active = btn.dataset.lang === lang;
      const primary = getComputedStyle(document.documentElement)
        .getPropertyValue('--primary').trim() || '#6366f1';
      btn.style.borderColor = active ? primary : '#e2e8f0';
      btn.style.color       = active ? primary : '#94a3b8';
      btn.style.background  = active ? 'rgba(99,102,241,.1)' : 'transparent';
    });
  }

  /* ── Inject language selector ────────────────────────────── */
  function injectLangSelector() {
    const topbarRight = document.querySelector('.topbar-right');
    if (!topbarRight || topbarRight.querySelector('.i18n-selector')) return;

    if (!document.getElementById('i18n-styles')) {
      const style = document.createElement('style');
      style.id = 'i18n-styles';
      style.textContent = `
        .i18n-selector{display:flex;gap:.25rem;align-items:center;margin-inline-end:.5rem}
        .i18n-btn{padding:.2rem .55rem;border-radius:999px;border:1.5px solid #e2e8f0;
          font-size:.67rem;font-weight:700;cursor:pointer;background:transparent;
          color:#94a3b8;transition:all .15s;letter-spacing:.04em;line-height:1.5}
        .i18n-btn:hover{border-color:var(--primary,#6366f1);color:var(--primary,#6366f1)}
      `;
      document.head.appendChild(style);
    }

    const bar = document.createElement('div');
    bar.className = 'i18n-selector';
    ['fr', 'en', 'ar', 'es'].forEach(l => {
      const btn = document.createElement('button');
      btn.className   = 'i18n-btn';
      btn.dataset.lang = l;
      btn.textContent  = l.toUpperCase();
      btn.type        = 'button';
      btn.onclick     = () => setLanguage(l);
      bar.appendChild(btn);
    });
    topbarRight.prepend(bar);
  }

  /* ── Set language ────────────────────────────────────────── */
  function setLanguage(l) {
    if (!T[l]) return;
    lang = l;
    localStorage.setItem('nexora_lang', lang);
    document.documentElement.lang = lang;
    document.documentElement.dir  = lang === 'ar' ? 'rtl' : 'ltr';
    document.body.classList.toggle('lang-ar', lang === 'ar');
    applyTranslations();
    document.dispatchEvent(new CustomEvent('i18n:changed', { detail: { lang } }));
  }

  /* ── Public API ──────────────────────────────────────────── */
  window.i18n = { t, setLanguage, applyTranslations, get currentLang() { return lang; } };
  window.t    = t;

  /* ── Auto-init on DOMContentLoaded ──────────────────────── */
  document.addEventListener('DOMContentLoaded', () => {
    document.documentElement.lang = lang;
    document.documentElement.dir  = lang === 'ar' ? 'rtl' : 'ltr';
    document.body.classList.toggle('lang-ar', lang === 'ar');
    injectLangSelector();
    applyTranslations();
  });

})();
