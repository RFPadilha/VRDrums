using System;
using System.Linq;
using System.Text;
using Melanchall.DryWetMidi.Common;
using Melanchall.DryWetMidi.Composing;
using Melanchall.DryWetMidi.Core;
using Melanchall.DryWetMidi.Interaction;
using Melanchall.DryWetMidi.Multimedia;
using Melanchall.DryWetMidi.Standards;
using UnityEngine;

namespace Melanchall.DryWetMidi.Demo
{
    public class DemoScript : MonoBehaviour
    {
        private const string OutputEndpointName = "Microsoft GS Wavetable Synth";

        private OutputEndpoint _outputEndpoint;
        private Playback _playback;

        private void Start()
        {
            Debug.Log(Melanchall.DryWetMidi.Configuration.LibraryConfiguration.GetConfigurationSummary());

            InitializeOutputEndpoint();
            var midiFile = CreateTestFile();
            InitializeFilePlayback(midiFile);
            StartPlayback();
        }

        private void OnApplicationQuit()
        {
            Debug.Log("Releasing playback and endpoint...");

            if (_playback != null)
            {
                _playback.NotesPlaybackStarted -= OnNotesPlaybackStarted;
                _playback.NotesPlaybackFinished -= OnNotesPlaybackFinished;
                _playback.Dispose();
            }

            if (_outputEndpoint != null)
                _outputEndpoint.Dispose();

            Debug.Log("Playback and endpoint released.");
        }

        private void InitializeOutputEndpoint()
        {
            Debug.Log($"Initializing output endpoint [{OutputEndpointName}]...");

            var allOutputEndpoints = OutputEndpoint.GetAll();
            if (!allOutputEndpoints.Any(d => d.Name == OutputEndpointName))
            {
                var allEndpointsList = string.Join(Environment.NewLine, allOutputEndpoints.Select(d => $"  {d.Name}"));
                Debug.Log($"There is no [{OutputEndpointName}] endpoint presented in the system. Here the list of all endpoints:{Environment.NewLine}{allEndpointsList}");
                return;
            }

            _outputEndpoint = OutputEndpoint.GetByName(OutputEndpointName);
            Debug.Log($"Output endpoint [{OutputEndpointName}] initialized.");
        }

        private MidiFile CreateTestFile()
        {
            Debug.Log("Creating test MIDI file...");

            var patternBuilder = new PatternBuilder()
                .SetNoteLength(MusicalTimeSpan.Eighth)
                .SetVelocity(SevenBitNumber.MaxValue)
                .ProgramChange(GeneralMidiProgram.Harpsichord);

            foreach (var noteNumber in SevenBitNumber.Values)
            {
                patternBuilder.Note(Melanchall.DryWetMidi.MusicTheory.Note.Get(noteNumber));
            }

            var midiFile = patternBuilder.Build().ToFile(TempoMap.Default);
            Debug.Log("Test MIDI file created.");

            return midiFile;
        }

        private void InitializeFilePlayback(MidiFile midiFile)
        {
            Debug.Log("Initializing playback...");

            _playback = midiFile.GetPlayback(_outputEndpoint);
            _playback.Loop = true;
            _playback.NotesPlaybackStarted += OnNotesPlaybackStarted;
            _playback.NotesPlaybackFinished += OnNotesPlaybackFinished;

            Debug.Log("Playback initialized.");
        }

        private void StartPlayback()
        {
            Debug.Log("Starting playback...");
            _playback.Start();
        }

        private void OnNotesPlaybackFinished(object sender, NotesEventArgs e)
        {
            LogNotes("Notes finished:", e);
        }

        private void OnNotesPlaybackStarted(object sender, NotesEventArgs e)
        {
            LogNotes("Notes started:", e);
        }

        private void LogNotes(string title, NotesEventArgs e)
        {
            var message = new StringBuilder()
                .AppendLine(title)
                .AppendLine(string.Join(Environment.NewLine, e.Notes.Select(n => $"  {n}")))
                .ToString();
            Debug.Log(message.Trim());
        }
    }
}
