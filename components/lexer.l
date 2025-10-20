%{
#include <stdio.h>
#include <string.h>

extern FILE *yyin;
extern int yylex(void);

// Check if string is a C keyword
int is_keyword(const char *s) {
    static const char *kw[] = {
        "auto","break","case","char","const","continue","default","do",
        "double","else","enum","extern","float","for","goto","if",
        "int","long","register","return","short","signed","sizeof","static",
        "struct","switch","typedef","union","unsigned","void","volatile","while"
    };
    for (size_t i = 0; i < sizeof(kw)/sizeof(kw[0]); ++i)
        if (strcmp(s, kw[i]) == 0) return 1;
    return 0;
}

// Print token in simple format
void print_token(int line, const char *lexeme, const char *type) {
    printf("%-4d | %-18s | %s\n", line, lexeme, type);
}

// Print table header
static void print_header(void) {
    printf("Line | Lexeme             | Token Type\n");
    printf("-----+--------------------+----------------\n");
}

%}

%option noyywrap yylineno

/* Regex definitions */
DIGIT      [0-9]
ID         [A-Za-z_][A-Za-z0-9_]*
WS         [ \t\r]+

%%

"/*"([^*]|\*+[^*/])*\*+"/"        { print_token(yylineno, yytext, "comment"); }
"//".*                             { print_token(yylineno, yytext, "comment"); }
"=="|">="|"<="|"!="|">"|"<"        { print_token(yylineno, yytext, "logical_op"); }
"="                                { print_token(yylineno, yytext, "assign_op"); }
"+"|"-"|"*"|"/"|"%"                { print_token(yylineno, yytext, "arithmetic_op"); }
"("|")"|"["|"]"|"{"|"}"            { print_token(yylineno, yytext, "parenthesis"); }
";"|":"|","                        { print_token(yylineno, yytext, "punctuation"); }

{ID}                               {
                                      if (is_keyword(yytext))
                                          print_token(yylineno, yytext, "keyword");
                                      else
                                          print_token(yylineno, yytext, "identifier");
                                   }

{DIGIT}+                           { print_token(yylineno, yytext, "constant"); }
{DIGIT}+"."{DIGIT}+                { print_token(yylineno, yytext, "constant"); }
{WS}                               { /* skip whitespace */ }
\n                                 { /* handled by yylineno */ }
.                                  { fprintf(stderr, "Error: Invalid character '%s' at line %d\n", yytext, yylineno);
                                     return 1; }

%%



int main(int argc, char **argv) {
    FILE *fp = NULL;
    if (argc > 1) {
        if (strcmp(argv[1], "-") == 0) {
            yyin = stdin;
            print_header();
            yylex();
            return 0;
        }
        fp = fopen(argv[1], "r");
        if (!fp) { perror("Error opening file"); return 1; }
        yyin = fp;
        print_header();
        yylex();
        fclose(fp);
    } else {
        int choice = 0;
        char filename[256];
        printf("Choose input mode:\n1) Manual input\n2) File input\n> ");
        fflush(stdout);

        if (scanf("%d", &choice) != 1) return 0;
        getchar(); 

        if (choice == 1) {
            printf("Enter code (end with Ctrl+D):\n\n");
            print_header();
            yyin = stdin;
            yylex();
        } else if (choice == 2) {
            printf("Enter filename: ");
            fflush(stdout);
            if (scanf("%255s", filename) != 1) return 1;
            fp = fopen(filename, "r");
            if (!fp) { perror("Error opening file"); return 1; }
            yyin = fp;
            print_header();
            yylex();
            fclose(fp);
        } else {
            printf("Invalid choice.\n");
        }
    }
    return 0;
}
