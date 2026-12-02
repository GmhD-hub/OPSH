import os
import sys

def execute_command(args):
    output_file = None
    append_mode = False
    if ">>" in args:
       index =args.index(">>")
       output_file = args[index + 1]
       append_mode = True
       args = args[:index]
    if ">" in args and ">>" not in args:
        index = args.index(">")
        output_file = args[index + 1]
        args = args[:index]  # conserve uniquement la commande et ses arguments avant >
    pid = os.fork()
    if pid == 0:
      print("Je suis le processus fils", flush=True)
      if output_file is not None:
         mode = os.O_APPEND if append_mode else os.O_TRUNC
         fd = os.open(output_file, os.O_WRONLY | os.O_CREAT | mode, 0o644)
         os.dup2(fd, 1)  # redirige stdout (1) vers le fichier ouvert par fd
         os.close(fd)  # ferme le descripteur de fichier original
      
      try:
        os.execvp(args[0], args)
      except OSError as erreur:
       print('Erreur lors de l\'exécution de la commande :', erreur, flush=True)
       os._exit(127)
    else:
        print("Je suis le processus père", flush=True)

        resultat =os.waitpid(pid,0)
        print("Résultat du waitpid :", resultat)

        code_sortie = os.waitstatus_to_exitcode(resultat[1]) # transformer le statut brut renvoyé 
                                                             # par waitpid() en code de sortie lisible.
        print("Code de sortie du processus fils :", code_sortie)
        return code_sortie
    
        print("Mon fils a terminé", flush=True)


if __name__ == "__main__": # variable spéciale créée automatiquement par Python
   code = execute_command(["ls", ">>", "resultat.txt"])
   print("Code de sortie de la commande :", code)
