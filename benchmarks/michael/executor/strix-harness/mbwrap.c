/* Michael Bench v31 exec wrapper (Linux counterpart of the Seatbelt write rules + "(deny process-fork)").
 * usage: mbwrap [--nofork] [--rw PATH]... -- CMD [ARGS...]
 *  - Landlock: every filesystem write/create/remove/rename is denied (EACCES, like Seatbelt's deny-default) except beneath
 *    the --rw paths (directories: all write rights; regular files: write/truncate only). Reads are not restricted here
 *    (the MXC Bubblewrap mounts already confine what is visible).
 *  - --nofork: seccomp filter; fork/vfork/non-thread clone -> EPERM, clone3 -> ENOSYS (threads still work).
 *  Both need no privileges (PR_SET_NO_NEW_PRIVS) and stack inside the Bubblewrap sandbox; then exec. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/landlock.h>
#include <linux/seccomp.h>
#include <sched.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#ifndef LANDLOCK_ACCESS_FS_REFER
#define LANDLOCK_ACCESS_FS_REFER (1ULL << 13)
#endif
#ifndef LANDLOCK_ACCESS_FS_TRUNCATE
#define LANDLOCK_ACCESS_FS_TRUNCATE (1ULL << 14)
#endif
#define DENY(nr, err) BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (nr), 0, 1), BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | (err))

static int nofork(void) {
    struct sock_filter f[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, AUDIT_ARCH_X86_64, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        BPF_JUMP(BPF_JMP | BPF_JGE | BPF_K, 0x40000000, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
        DENY(__NR_fork, EPERM), DENY(__NR_vfork, EPERM), DENY(__NR_clone3, ENOSYS),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_clone, 0, 3),
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[0])),
        BPF_JUMP(BPF_JMP | BPF_JSET | BPF_K, CLONE_THREAD, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog prog = { .len = sizeof f / sizeof f[0], .filter = f };
    return prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog);
}

int main(int argc, char **argv) {
    int i = 1, fork_deny = 0, nrw = 0; const char *rw[512];
    for (; i < argc && strcmp(argv[i], "--"); i++) {
        if (!strcmp(argv[i], "--nofork")) fork_deny = 1;
        else if (!strcmp(argv[i], "--rw") && i + 1 < argc && nrw < 512) rw[nrw++] = argv[++i];
        else { fprintf(stderr, "mbwrap: bad argument %s\n", argv[i]); return 2; }
    }
    if (i >= argc - 1) { fprintf(stderr, "usage: mbwrap [--nofork] [--rw PATH]... -- CMD [ARGS...]\n"); return 2; }
    int abi = syscall(SYS_landlock_create_ruleset, NULL, 0, LANDLOCK_CREATE_RULESET_VERSION);
    if (abi < 3) { fprintf(stderr, "mbwrap: Landlock ABI >= 3 required (got %d)\n", abi); return 126; }
    uint64_t file_rights = LANDLOCK_ACCESS_FS_WRITE_FILE | LANDLOCK_ACCESS_FS_TRUNCATE;
    uint64_t dir_rights = file_rights | LANDLOCK_ACCESS_FS_REMOVE_DIR | LANDLOCK_ACCESS_FS_REMOVE_FILE |
        LANDLOCK_ACCESS_FS_MAKE_CHAR | LANDLOCK_ACCESS_FS_MAKE_DIR | LANDLOCK_ACCESS_FS_MAKE_REG |
        LANDLOCK_ACCESS_FS_MAKE_SOCK | LANDLOCK_ACCESS_FS_MAKE_FIFO | LANDLOCK_ACCESS_FS_MAKE_BLOCK |
        LANDLOCK_ACCESS_FS_MAKE_SYM | LANDLOCK_ACCESS_FS_REFER;
    struct landlock_ruleset_attr ra = { .handled_access_fs = dir_rights };
    int rs = syscall(SYS_landlock_create_ruleset, &ra, sizeof ra, 0);
    if (rs < 0) { perror("mbwrap: landlock ruleset"); return 126; }
    rw[nrw++] = "/dev/null";
    for (int k = 0; k < nrw; k++) {
        struct stat st; int fd = open(rw[k], O_PATH | O_CLOEXEC);
        if (fd < 0) continue;                         /* absent grant: nothing to allow */
        fstat(fd, &st);
        struct landlock_path_beneath_attr pb = { .allowed_access = S_ISDIR(st.st_mode) ? dir_rights : file_rights, .parent_fd = fd };
        if (syscall(SYS_landlock_add_rule, rs, LANDLOCK_RULE_PATH_BENEATH, &pb, 0)) { perror(rw[k]); return 126; }
        close(fd);
    }
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) || syscall(SYS_landlock_restrict_self, rs, 0)) { perror("mbwrap: landlock"); return 126; }
    close(rs);
    if (fork_deny && nofork()) { perror("mbwrap: seccomp"); return 126; }
    execvp(argv[i + 1], argv + i + 1);
    perror("mbwrap: exec"); return 127;
}
