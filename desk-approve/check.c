// Exercise a disposable service directory. Never starts a session or sets credentials.
#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int respond(int count, const struct pam_message **msg, struct pam_response **reply, void *data) {
    (void)data;
    char token[64];
    if (count != 1 || msg[0]->msg_style != PAM_PROMPT_ECHO_OFF ||
        !fgets(token, sizeof(token), stdin)) return PAM_CONV_ERR;
    token[strcspn(token, "\n")] = 0;
    if (strlen(token) != 13 || strncmp(token, "phone", 5) || strspn(token+5, "0123456789") != 8)
        return PAM_CONV_ERR;
    *reply = calloc(1, sizeof(**reply));
    if (!*reply) return PAM_BUF_ERR;
    (*reply)->resp = strdup(token);
    return (*reply)->resp ? PAM_SUCCESS : PAM_BUF_ERR;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    pam_handle_t *handle = NULL;
    struct pam_conv conv = {respond, NULL};
    int result = pam_start_confdir(argv[2], argv[3], &conv, argv[1], &handle);
    if (result == PAM_SUCCESS) {
        result = pam_authenticate(handle, 0);
        pam_end(handle, result);
    }
    if (result != PAM_SUCCESS) fprintf(stderr, "Approval test failed (%d)\n", result);
    return result == PAM_SUCCESS ? 0 : 1;
}
