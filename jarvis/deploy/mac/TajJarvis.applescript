-- TajJarvis as an ordinary Mac application. It starts the assistant, keeps it running while it is open, and is the
-- program macOS asks permissions for. Keep this file ASCII and change it rarely: macOS ties permissions to its build.
property launcher : "@LAUNCHER@"
property logFile : "@LOG@"

on startJarvis()
	try
		do shell script "TAJJARVIS_APP=1 /bin/bash " & quoted form of launcher & " > " & quoted form of logFile & " 2>&1"
	on error
		set why to "See " & logFile
		try
			set why to do shell script "tail -n 8 " & quoted form of logFile
		end try
		activate
		display dialog why buttons {"OK"} default button 1 with title "TajJarvis" with icon caution
	end try
end startJarvis

on run
	startJarvis()
end run

on reopen
	startJarvis()
end reopen

on idle
	return 3600
end idle

on quit
	try
		do shell script "/bin/bash " & quoted form of launcher & " stop"
	end try
	continue quit
end quit
