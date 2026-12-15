// Only the isolated verifier gets the eight-digit correlation code.
#define _GNU_SOURCE
#include <security/pam_modules.h>
#include <security/pam_ext.h>
#include <errno.h>
#include <fcntl.h>
#include <spawn.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <syslog.h>
#include <unistd.h>

#ifndef DESK_PYTHON
#define DESK_PYTHON "/usr/bin/python"
#endif
#ifndef DESK_VERIFIER
#define DESK_VERIFIER "/usr/local/lib/desk-approve/passkey.py"
#endif

static int request(const char *host, const char *user, const char *service, const char *code) {
    int fds[2], status = 0, success = 0;
    if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, fds) < 0) return 0;
    posix_spawn_file_actions_t actions;
    if (fds[1] <= 2 || posix_spawn_file_actions_init(&actions)) goto done;
    pid_t child;
    char *args[] = {DESK_PYTHON, "-I", "-B", DESK_VERIFIER,
                    (char *)host, (char *)user, (char *)service, NULL};
    char *env[] = {"PATH=/usr/bin", "LANG=C.UTF-8", NULL};
    if (!posix_spawn_file_actions_adddup2(&actions, fds[1], STDIN_FILENO) &&
        !posix_spawn_file_actions_adddup2(&actions, fds[1], STDOUT_FILENO) &&
        !posix_spawn_file_actions_addopen(&actions, STDERR_FILENO, "/dev/null", O_WRONLY, 0) &&
        !posix_spawn_file_actions_addclosefrom_np(&actions, 3) &&
        !posix_spawn(&child, DESK_PYTHON, &actions, NULL, args, env)) {
        close(fds[1]);
        fds[1] = -1;
        ssize_t sent = send(fds[0], code, 8, MSG_NOSIGNAL);
        shutdown(fds[0], SHUT_WR);
        pid_t result;
        do { result = waitpid(child, &status, 0); } while (result < 0 && errno == EINTR);
        char reply[9];
        success = sent == 8 && result == child && WIFEXITED(status) && WEXITSTATUS(status) == 0 &&
                  recv(fds[0], reply, sizeof(reply), MSG_DONTWAIT) == 8 && !memcmp(reply, "verified", 8);
    }
    posix_spawn_file_actions_destroy(&actions);
done:
    if (fds[1] >= 0) close(fds[1]);
    close(fds[0]);
    return success;
}

int pam_sm_authenticate(pam_handle_t *pamh, int flags, int argc, const char **argv) {
    (void)flags;
    const char *user = NULL, *token = NULL;
    const void *item = NULL;
    if (argc != 2 || pam_get_user(pamh, &user, NULL) != PAM_SUCCESS || !user ||
        strcmp(user, argv[0]) || pam_get_item(pamh, PAM_SERVICE, &item) != PAM_SUCCESS || !item)
        return PAM_IGNORE;
    const char *service = item;
    if (strcmp(service, "omarchy-login") && strcmp(service, "omarchy-lock-password"))
        return PAM_IGNORE;
    // pam_unix try_first_pass reuses the same token for ordinary passwords.
    if (pam_get_authtok(pamh, PAM_AUTHTOK, &token, NULL) != PAM_SUCCESS || !token)
        return PAM_AUTH_ERR;
    if (strncmp(token, "phone", 5) || strlen(token) != 13 || strspn(token+5, "0123456789") != 8)
        return PAM_IGNORE;
    char code[9];
    memcpy(code, token+5, sizeof(code));
    if (pam_set_item(pamh, PAM_AUTHTOK, NULL) != PAM_SUCCESS) return PAM_AUTH_ERR;
    int valid = request(argv[1], user, service, code);
    pam_syslog(pamh, valid ? LOG_INFO : LOG_NOTICE, "Desk Approve %s for %s on %s",
               valid ? "verified" : "denied", user, service);
    return valid ? PAM_SUCCESS : PAM_AUTH_ERR;
}

int pam_sm_setcred(pam_handle_t *pamh, int flags, int argc, const char **argv) {
    (void)pamh; (void)flags; (void)argc; (void)argv;
    return PAM_IGNORE;
}
